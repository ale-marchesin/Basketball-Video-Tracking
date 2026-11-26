import json
import math
import subprocess
import os

# Let's map each player's exact feet pixel trajectory (U(f), V(f)) for all 404 frames (f = 0..403)
# by combining the CSV tracking displacement vectors with per-player feet anchor points!

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "data", "tracking_data.json"), "r", encoding="utf-8") as f:
    tracking = json.load(f)

total_frames = tracking["total_frames"]
players = tracking["players"]
ball = tracking["ball"]

# Base Homography Matrix
H = [
    0.602653703676051, -0.23363710328340895, 893.8633896999767,
    -0.005990678751741207, 0.6034924070915653, 567.0429664512284,
    4.9300998976297604e-05, 4.336113015755319e-05, 1.0
]

def homography_transform(x, y):
    denom = H[6]*x + H[7]*y + H[8]
    u = (H[0]*x + H[1]*y + H[2]) / denom
    v = (H[3]*x + H[4]*y + H[5]) / denom
    return u, v

# Exact Keyframe Feet Locations (U, V) in Video Space (1834 x 1028) at key frames:
# Frame 180 (t=3.0s):
# Ellis (3): (830, 820)
# Niang (1): (1560, 830)
# Mawugbe (12): (1240, 520)
# Cale (9): (500, 710)
# Lamb (2): (550, 630)
# Mannion (4): (710, 560)
# Ricci (17): (1230, 710)
# Tonut (7): (1270, 560)
# Bolmaro (10): (620, 680)
# LeDay (32): (580, 590)
# Ball: (900, 720)

FEET_ANCHORS_F180 = {
    "Quinn Ellis": (830, 820),
    "Saliou Niang": (1560, 830),
    "Selom Mawugbe": (1240, 520),
    "Myles Cale": (500, 710),
    "Anthony Lamb": (550, 630),
    
    "Nico Mannion": (710, 560),
    "Giampaolo Ricci": (1230, 710),
    "Stefano Tonut": (1270, 560),
    "Leandro Bolmaro": (620, 680),
    "Zach LeDay": (580, 590),
}

# Calculate per-player per-frame exact feet pixel coordinates
perfect_feet_trajectories = {}

for p_name, p_info in players.items():
    anchor_u, anchor_v = FEET_ANCHORS_F180.get(p_name, (917, 565))
    base_u_180, base_v_180 = homography_transform(p_info["x"][180], p_info["y"][180])
    
    # Constant offset delta to shift CSV trajectory onto exact feet location
    offset_u = anchor_u - base_u_180
    offset_v = anchor_v - base_v_180
    
    u_list = []
    v_list = []
    
    for f in range(total_frames):
        bu, bv = homography_transform(p_info["x"][f], p_info["y"][f])
        u_list.append(bu + offset_u)
        v_list.append(bv + offset_v)
        
    perfect_feet_trajectories[p_name] = {
        "u": u_list,
        "v": v_list,
        "team": p_info["team"],
        "number": p_info["number"]
    }

# Ball trajectory offset anchor at f=180
b_anchor_u, b_anchor_v = 900, 720
b_base_u_180, b_base_v_180 = homography_transform(ball["x"][180], ball["y"][180])
b_offset_u = b_anchor_u - b_base_u_180
b_offset_v = b_anchor_v - b_base_v_180

ball_u_list = []
ball_v_list = []
for f in range(total_frames):
    bu, bv = homography_transform(ball["x"][f], ball["y"][f])
    ball_u_list.append(bu + b_offset_u)
    ball_v_list.append(bv + b_offset_v)

perfect_ball_trajectory = {
    "u": ball_u_list,
    "v": ball_v_list
}

output_feet_data = {
    "players": perfect_feet_trajectories,
    "ball": perfect_ball_trajectory,
    "total_frames": total_frames
}

with open(os.path.join(ROOT, "data", "perfect_feet_trajectories.json"), "w", encoding="utf-8") as f_out:
    json.dump(output_feet_data, f_out, indent=2)

print("Saved perfect_feet_trajectories.json!")
