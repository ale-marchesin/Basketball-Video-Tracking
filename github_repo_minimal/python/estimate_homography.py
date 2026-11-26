import json
import math
import subprocess

# Player positions at t=3.0s in CSV:
# Quinn Ellis (Trentino): X=-100.6, Y=-164.2 -> In video approx (820, 680)
# Stefano Tonut (Milano #7): X=306.4, Y=-104.7 -> In video approx (1165, 595)
# Saliou Niang (Trentino #1): X=683.8, Y=-186.9 -> In video approx (1450, 395)
# Selom Mawugbe (Trentino #12): X=581.2, Y=22.1 -> In video approx (1360, 555)
# Giampaolo Ricci (Milano #17): X=354.0, Y=59.4 -> In video approx (1200, 665)
# Nico Mannion (Milano #4): X=-327.0, Y=-5.5 -> In video approx (530, 480)
# Anthony Lamb (Trentino #2): X=-426.6, Y=85.8 -> In video approx (300, 590)
# Myles Cale (Trentino #9): X=-523.0, Y=193.0 -> In video approx (260, 660)
# Leandro Bolmaro (Milano #10): X=-211.6, Y=203.3 -> In video approx (500, 710)
# Zach LeDay (Milano #32): X=-211.9, Y=105.5 -> In video approx (520, 600)
# Ball: X=2.9, Y=-248.0 -> In video approx (900, 650)

# Court Landmarks in Video Pixels (1834 x 1028 resolution):
# Center circle center (0,0): approx (917, 565)
# Center line top (0, -425): approx (1040, 335)
# Center line bottom (0, 425): approx (820, 840)
# Right Key / Free Throw Line center (650, 0): approx (1250, 570)
# Left Key area (-650, 0): approx (200, 550)

# 2D Homography solver using Direct Linear Transformation (DLT)
def solve_homography(pts_src, pts_dst):
    # pts_src: [(x, y), ...], pts_dst: [(u, v), ...]
    # Matrix A for A * h = 0
    A = []
    for (x, y), (u, v) in zip(pts_src, pts_dst):
        A.append([-x, -y, -1, 0, 0, 0, x*u, y*u, u])
        A.append([0, 0, 0, -x, -y, -1, x*v, y*v, v])
    
    # Solve system using Gaussian elimination / SVD via power iteration or least squares
    # Since numpy is not available, we solve system A^T * A * h = 0
    # Or Gaussian elimination on Ah = b by setting h9 = 1.0
    N = len(A)
    # Build 8x8 system for h1..h8 with h9 = 1
    M = []
    B = []
    for row in A:
        M.append(row[:8])
        B.append(-row[8])
    
    # Normal equations M^T * M * H8 = M^T * B
    MtM = [[0.0]*8 for _ in range(8)]
    MtB = [0.0]*8
    for i in range(8):
        for j in range(8):
            MtM[i][j] = sum(M[k][i] * M[k][j] for k in range(N))
        MtB[i] = sum(M[k][i] * B[k] for k in range(N))
    
    # Solve MtM * H8 = MtB via Gaussian elimination
    for i in range(8):
        # Pivot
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
    u = (h[0]*x + h[1]*y + h[2]) / (h[6]*x + h[7]*y + h[8])
    v = (h[3]*x + h[4]*y + h[5]) / (h[6]*x + h[7]*y + h[8])
    return u, v

if __name__ == "__main__":
    # Point correspondences: (Court X, Court Y) -> (Pixel U, Pixel V)
    src = [
        (0, 0),         # Center circle
        (0, -425),      # Center top
        (0, 425),       # Center bottom
        (650, 0),       # Right Key FT
        (683.8, -186.9),# Saliou Niang
        (306.4, -104.7),# Stefano Tonut
        (581.2, 22.1),  # Selom Mawugbe
        (-327.0, -5.5), # Nico Mannion
        (-426.6, 85.8), # Anthony Lamb
        (-523.0, 193.0),# Myles Cale
        (-211.6, 203.3) # Leandro Bolmaro
    ]
    dst = [
        (917, 565),
        (1040, 335),
        (820, 840),
        (1250, 570),
        (1450, 395),
        (1165, 595),
        (1360, 555),
        (530, 480),
        (300, 590),
        (260, 660),
        (500, 710)
    ]
    
    H = solve_homography(src, dst)
    print("Computed Homography H:", H)
    
    print("\nVerification of Transformed Points:")
    for (x, y), (u_true, v_true) in zip(src, dst):
        u_pred, v_pred = transform_point(H, x, y)
        err = math.sqrt((u_pred - u_true)**2 + (v_pred - v_true)**2)
        print(f"Court ({x:6.1f}, {y:6.1f}) -> Pred ({u_pred:6.1f}, {v_pred:6.1f}) vs True ({u_true:4d}, {v_true:4d}) | Error: {err:4.1f} px")
