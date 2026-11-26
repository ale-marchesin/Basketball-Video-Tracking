import cv2, numpy as np, math, os
from scipy.optimize import minimize

Href = np.array([0.602653703676051,-0.23363710328340895,893.8633896999767,
                 -0.005990678751741207,0.6034924070915653,567.0429664512284,
                 4.9300998976297604e-05,4.336113015755319e-05,1.0]).reshape(3,3)
SX, SY = 0.012615, 0.017647

cap = cv2.VideoCapture(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "video", "Sequenza 01_1.mp4")); ok, fr = cap.read(); cap.release()
H, W = fr.shape[:2]
hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
v = hsv[:,:,2].astype(np.float32); s = hsv[:,:,1].astype(np.float32)
mask = ((v>150)&(s<55)).astype(np.uint8)*255
# escludi zona alta (arena/panchine)
mask[:250,:] = 0
# rimuovi blob "pieni" (maglie dei giocatori)
n,lab,stats,_ = cv2.connectedComponentsWithStats(mask, 8)
keep = np.zeros_like(mask)
for i in range(1,n):
    x,y,w,h,a = stats[i]
    if a>2500 or (w>60 and h>60):   # blob compatto = maglia
        continue
    keep[lab==i]=255
dt = cv2.distanceTransform(255-keep, cv2.DIST_L2, 3)

def model_pts():
    P=[]
    for x in np.linspace(-1,14,60): P += [(x,7.5),(x,-7.5)]
    for y in np.linspace(-7.5,7.5,30): P += [(14,y),(0,y)]
    for x in np.linspace(8.2,14,14): P += [(x,2.45),(x,-2.45)]
    for y in np.linspace(-2.45,2.45,10): P += [(8.2,y)]
    for t in np.linspace(0,2*math.pi,80):
        if abs(6.75*math.sin(t))<=6.6: P.append((12.425+6.75*math.cos(t),6.75*math.sin(t)))
        P.append((1.8*math.cos(t),1.8*math.sin(t)))
    return np.array(P,float)
MP = model_pts()

# H iniziale
def h_from(Hinit):
    return np.array(Hinit,float).reshape(3,3)/Hinit[8]
x0 = np.array([Href[0,0]/SX, Href[0,1]/SY, Href[0,2],
               Href[1,0]/SX, Href[1,1]/SY, Href[1,2],
               Href[2,0]*SX, Href[2,1]*SY, 1.0])
def project(p, x):
    Hm = np.array([x[0],x[1],x[2],x[3],x[4],x[5],x[6],x[7],1.0]).reshape(3,3)
    d = Hm[2,0]*p[:,0]+Hm[2,1]*p[:,1]+Hm[2,2]
    u = (Hm[0,0]*p[:,0]+Hm[0,1]*p[:,1]+Hm[0,2])/d
    vv = (Hm[1,0]*p[:,0]+Hm[1,1]*p[:,1]+Hm[1,2])/d
    return u, vv
def cost(x):
    u,vv = project(MP, x)
    ui = np.clip(u,0,W-1); vi = np.clip(vv,0,H-1)
    vals = cv2.remap(dt.astype(np.float32), ui.astype(np.float32).reshape(1,-1), vi.astype(np.float32).reshape(1,-1), cv2.INTER_LINEAR)[0]
    pen = np.mean((u<0)|(u>W)|(vv<0)|(vv>H))*300
    return float(vals.mean()+pen)
print("costo iniziale:", round(cost(x0),2))
res = minimize(cost, x0, method="Powell", options={"maxiter":20000,"xtol":1e-4,"ftol":1e-4})
print("costo finale:", round(float(res.fun),2))
Hf = np.array([res.x[0],res.x[1],res.x[2],res.x[3],res.x[4],res.x[5],res.x[6],res.x[7],1.0]).reshape(3,3)
np.save("H_court.npy", Hf)
def P(x,y):
    d=Hf[2,0]*x+Hf[2,1]*y+Hf[2,2]; return (int((Hf[0,0]*x+Hf[0,1]*y+Hf[0,2])/d), int((Hf[1,0]*x+Hf[1,1]*y+Hf[1,2])/d))
im=fr.copy()
def L(a,b,c,w=2): cv2.line(im,P(*a),P(*b),c,w)
for s2 in(-1,1): L((0,s2*7.5),(14,s2*7.5),(255,140,0))
L((14,-7.5),(14,7.5),(0,0,255)); L((0,-7.5),(0,7.5),(255,255,0))
for s2 in(-1,1): L((8.2,s2*2.45),(14,s2*2.45),(0,255,255))
L((8.2,-2.45),(8.2,2.45),(0,255,255))
pts=[P(12.425+6.75*math.cos(t),6.75*math.sin(t)) for t in np.linspace(0,2*math.pi,90) if abs(6.75*math.sin(t))<=6.6]
cv2.polylines(im,[np.array(pts)],False,(0,255,0),2)
cv2.imwrite("cal3.png",cv2.resize(im,(1400,785)))
print("saved cal3.png")
