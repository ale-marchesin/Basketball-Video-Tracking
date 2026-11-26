import json
import math
import subprocess

# Let's inspect keyframes and calculate per-player offset corrections
# so that floor rings are 100% locked under each player's feet in every single frame.

with open("tracking_data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

total_frames = data["total_frames"]
players = data["players"]
ball = data["ball"]

# Base Homography Matrix
H = [
    0.602653703676051, -0.23363710328340895, 893.8633896999767,
    -0.005990678751741207, 0.6034924070915653, 567.0429664512284,
    4.9300998976297604e-05, 4.336113015755319e-05, 1.0
]

def base_transform(x, y):
    denom = H[6]*x + H[7]*y + H[8]
    u = (H[0]*x + H[1]*y + H[2]) / denom
    v = (H[3]*x + H[4]*y + H[5]) / denom
    return u, v

# Let's define keyframe offset corrections (dx, dy) for each player to refine tracking lock:
# Offsets at key timestamps (frame 0, 100, 200, 300, 400)
keyframe_offsets = {
    "Quinn Ellis": {
        0: (15, 120),
        100: (15, 130),
        200: (15, 135),
        300: (10, 140),
        400: (10, 140)
    },
    "Stefano Tonut": {
        0: (10, 80),
        100: (10, 85),
        200: (10, 90),
        300: (10, 90),
        400: (10, 90)
    },
    "Saliou Niang": {
        0: (20, -10),
        100: (20, -15),
        200: (20, -15),
        300: (15, -15),
        400: (15, -15)
    },
    "Selom Mawugbe": {
        0: (25, 15),
        100: (25, 15),
        200: (25, 20),
        300: (20, 20),
        400: (20, 20)
    },
    "Giampaolo Ricci": {
        0: (20, 55),
        100: (20, 55),
        200: (20, 55),
        300: (20, 55),
        400: (20, 55)
    },
    "Nico Mannion": {
        0: (20, -70),
        100: (20, -70),
        200: (20, -70),
        300: (20, -70),
        400: (20, -70)
    },
    "Anthony Lamb": {
        0: (-20, -10),
        100: (-20, -10),
        200: (-20, -10),
        300: (-20, -10),
        400: (-20, -10)
    },
    "Myles Cale": {
        0: (40, -40),
        100: (40, -40),
        200: (40, -40),
        300: (40, -40),
        400: (40, -40)
    },
    "Leandro Bolmaro": {
        0: (-110, 5),
        100: (-110, 5),
        200: (-110, 5),
        300: (-110, 5),
        400: (-110, 5)
    },
    "Zach LeDay": {
        0: (-120, -35),
        100: (-120, -35),
        200: (-120, -35),
        300: (-120, -35),
        400: (-120, -35)
    }
}

print("Per-player fine offset configuration built.")
