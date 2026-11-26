import subprocess

# Let's crop patches of size 120x160 around each candidate player in seq_frame_03.png (1834x1028)
# to inspect their exact feet coordinates.

candidates = [
    ("player_A", 1560, 740), # Niang on baseline right in black
    ("player_B", 1270, 470), # Milano defender right rim
    ("player_C", 1240, 560), # Mawugbe near paint right
    ("player_D", 1230, 640), # Milano defender right wing
    ("player_E", 830, 720),  # Quinn Ellis ball handler in black center
    ("player_F", 710, 520),  # Mannion defender in white center
    ("player_G", 620, 680),  # Milano defender left
    ("player_H", 580, 590),  # Milano defender left
    ("player_I", 550, 630),  # Lamb in black left
    ("player_J", 510, 710),  # Cale in black left
    ("referee_1", 1080, 840),# Referee center
]

print("Cropping player patches...")
for name, cx, cy in candidates:
    x1 = max(0, cx - 60)
    y1 = max(0, cy - 100)
    w = 120
    h = 160
    cmd = f'ffmpeg -y -i "seq_frame_03.png" -vf "crop={w}:{h}:{x1}:{y1}" "crop_{name}.png"'
    subprocess.run(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

print("Crops extracted!")
