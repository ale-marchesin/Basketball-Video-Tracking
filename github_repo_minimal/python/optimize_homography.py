import json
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

# Precise point correspondences derived from matching player feet positions across video frames:
# Frame resolution: 1834 x 1028
src_pts = [
    # (Court X, Court Y)
    (-100.6, -164.2),  # Ellis t=3s
    (306.4, -104.7),   # Tonut t=3s
    (683.8, -186.9),   # Niang t=3s
    (581.2, 22.1),     # Mawugbe t=3s
    (354.0, 59.4),     # Ricci t=3s
    (-327.0, -5.5),    # Mannion t=3s
    (-426.6, 85.8),    # Lamb t=3s
    (-523.0, 193.0),   # Cale t=3s
    (-211.6, 203.3),   # Bolmaro t=3s
    (-211.9, 105.5),   # LeDay t=3s
    
    # Key court markings:
    (0, 0),            # Center Circle Center
    (650, 0),          # Right Key Free Throw Center
    (0, -425),         # Center line top
    (0, 425),          # Center line bottom
]

dst_pts = [
    # (Video Pixel U, Video Pixel V)
    (835, 665),        # Ellis
    (1150, 605),       # Tonut
    (1450, 410),       # Niang
    (1335, 570),       # Mawugbe
    (1180, 660),       # Ricci
    (530, 500),        # Mannion
    (320, 580),        # Lamb
    (220, 650),        # Cale
    (460, 690),        # Bolmaro
    (480, 600),        # LeDay
    
    (917, 565),        # Center circle
    (1250, 570),       # Right Key FT
    (1040, 335),       # Center top
    (820, 840),        # Center bottom
]

H = solve_homography(src_pts, dst_pts)

print("Optimized Homography H Matrix:")
print(H)

print("\nValidation across points:")
for (x, y), (u_true, v_true) in zip(src_pts, dst_pts):
    u_pred, v_pred = transform_point(H, x, y)
    err = math.sqrt((u_pred - u_true)**2 + (v_pred - v_true)**2)
    print(f"Court ({x:6.1f}, {y:6.1f}) -> Pred ({u_pred:6.1f}, {v_pred:6.1f}) vs True ({u_true:4d}, {v_true:4d}) | Error: {err:4.1f} px")
