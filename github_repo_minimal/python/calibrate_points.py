import subprocess

# Let's crop 100x100 patches around each estimated player position in seq_frame_03.png
# to accurately pinpoint exact player pixel centers in the video.

players_approx = {
    "Tonut": (1165, 595),
    "LeDay": (520, 600),
    "Ball": (900, 650),
    "Lamb": (300, 590),
    "Niang": (1450, 395),
    "Cale": (260, 660),
    "Ricci": (1200, 665),
    "Bolmaro": (500, 710),
    "Mawugbe": (1360, 555),
    "Ellis": (820, 680),
    "Mannion": (530, 480)
}

print("Player approx locations defined.")
