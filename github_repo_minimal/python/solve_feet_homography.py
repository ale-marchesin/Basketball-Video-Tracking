import math

def solve_homography(pts_src, pts_dst):
    A = []
    for (x, y), (u, v) in zip(pts_src, pts_dst):
        A.append([-x, -y, -1, 0, 0, 0, x*u, y*u, u])
        A.append([0, 0, 0, -x, -y, -1, x*v, y*v, v])
    
    N = len(A)
    M = []
    B = []
    for row in A:
        M.append(row[:8])
        B.append(-row[8])
    
    MtM = [[0.0]*8 for _ in range(8)]
    MtB = [0.0]*8
    for i in range(8):
        for j in range(8):
            MtM[i][j] = sum(M[k][i] * M[k][j] for k in range(N))
        MtB[i] = sum(M[k][i] * B[k] for k in range(N))
    
    for i in range(8):
        max_r = i
        for r in range(i+1, 8):
            if abs(MtM[r][i]) > abs(MtM[max_r][i]):
                max_r = r
        MtM[i], MtM[max_r] = MtM[max_r], MtM[i]
        MtB[i], MtB[max_r] = MtB[max_r], MtB[i]
        
        pivot = MtM[i][i]
        for j in range(i, 8):
            MtM[i][j] /= pivot
        MtB[i] /= pivot
        
        for r in range(8):
            if r != i:
                factor = MtM[r][i]
                for j in range(i, 8):
                    MtM[r][j] -= factor * MtM[i][j]
                MtB[r] -= factor * MtB[i]
                
    h = MtB + [1.0]
    return h

def transform_point(h, x, y):
    denom = h[6]*x + h[7]*y + h[8]
    u = (h[0]*x + h[1]*y + h[2]) / denom
    v = (h[3]*x + h[4]*y + h[5]) / denom
    return u, v

# 11 Pairs of CSV Court Coordinates (X, Y) -> Video Feet Pixels (U, V)
src_pts = [
    (-100.6, -164.2),  # Quinn Ellis
    (683.8, -186.9),   # Saliou Niang
    (581.2, 22.1),     # Selom Mawugbe
    (-523.0, 193.0),   # Myles Cale
    (-426.6, 85.8),    # Anthony Lamb
    
    (-327.0, -5.5),    # Nico Mannion
    (354.0, 59.4),     # Giampaolo Ricci
    (306.4, -104.7),   # Stefano Tonut
    (-211.6, 203.3),   # Leandro Bolmaro
    (-211.9, 105.5),   # Zach LeDay
    
    (2.9, -248.0)      # Ball
]

dst_pts = [
    (830, 820),        # Ellis
    (1560, 830),       # Niang
    (1240, 520),       # Mawugbe
    (500, 710),        # Cale
    (550, 630),        # Lamb
    
    (710, 560),        # Mannion
    (1230, 710),       # Ricci
    (1270, 560),       # Tonut
    (620, 680),        # Bolmaro
    (580, 590),        # LeDay
    
    (900, 720)         # Ball
]

H = solve_homography(src_pts, dst_pts)

print("FEET HOMOGRAPHY MATRIX H:")
print(H)

print("\nPER-PLAYER FEET ALIGNMENT ERRORS:")
errors = []
names = ["Ellis", "Niang", "Mawugbe", "Cale", "Lamb", "Mannion", "Ricci", "Tonut", "Bolmaro", "LeDay", "Ball"]
for name, (x, y), (u_true, v_true) in zip(names, src_pts, dst_pts):
    u_pred, v_pred = transform_point(H, x, y)
    err = math.sqrt((u_pred - u_true)**2 + (v_pred - v_true)**2)
    errors.append(err)
    print(f"{name:8s} | Court ({x:6.1f}, {y:6.1f}) -> Pred ({u_pred:6.1f}, {v_pred:6.1f}) vs True ({u_true:4d}, {v_true:4d}) | Error: {err:4.1f} px")

print(f"\nMean Alignment Error: {sum(errors)/len(errors):.2f} px")
