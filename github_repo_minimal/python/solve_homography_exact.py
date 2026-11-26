import math

def solve_homography(pts_src, pts_dst):
    # pts_src: [(x, y), ...], pts_dst: [(u, v), ...]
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

# Precise Court Landmarks (1834 x 1028):
src_pts = [
    (0, -425),      # Center top
    (0, 0),         # Center circle
    (0, 425),       # Center bottom
    (500, -180),    # Right Key Top-Left
    (950, -180),    # Right Key Top-Right
    (500, 180),     # Right Key Bottom-Left
    (950, 180),     # Right Key Bottom-Right
    (650, 0),       # Right FT Center
    (-650, 0),      # Left FT Center
    (-500, -180),   # Left Key Top-Right
    (-500, 180),    # Left Key Bottom-Right
]

dst_pts = [
    (1040, 335),
    (917, 565),
    (820, 840),
    (1175, 470),
    (1480, 410),
    (1095, 670),
    (1335, 595),
    (1250, 570),
    (550, 550),
    (620, 480),
    (520, 680),
]

H = solve_homography(src_pts, dst_pts)

print("Exact Homography Matrix H:")
print(H)

print("\nLandmark Error Analysis:")
errors = []
for (x, y), (u_true, v_true) in zip(src_pts, dst_pts):
    u_pred, v_pred = transform_point(H, x, y)
    err = math.sqrt((u_pred - u_true)**2 + (v_pred - v_true)**2)
    errors.append(err)
    print(f"Court ({x:5.0f}, {y:5.0f}) -> Pred ({u_pred:6.1f}, {v_pred:6.1f}) vs True ({u_true:4d}, {v_true:4d}) | Error: {err:4.1f} px")

print(f"\nMean Error: {sum(errors)/len(errors):.2f} px")
