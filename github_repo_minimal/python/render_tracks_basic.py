#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Demo: video con i cerchi tracciati (posizioni accurate dal video)."""
import cv2, json, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
import numpy as np

EXCLUDE = {1, 11, 83, 84, 23, 51, 58, 94, 113, 17}   # arbitri / panchine / fotografi


def main():
    tracks = json.load(open(os.path.join(HERE, "data", "tracks.json")))
    tracks = [t for t in tracks if t["id"] not in EXCLUDE]
    byframe = {}
    for t in tracks:
        for p in t["pts"]:
            byframe.setdefault(int(p[0]), []).append((t["id"], p[1], p[2], t["team"]))
    cap = cv2.VideoCapture(os.path.join(HERE, "video", "Sequenza 01_1.mp4"))
    src = os.path.join(HERE, "video", "Sequenza 01_1.mp4")
    out = os.path.join(HERE, "tracking_demo.mp4")
    cap.release()
    import subprocess
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", src,
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    fo = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", "1834x1028", "-r", "60", "-i", "-", "-i", src,
                           "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "20",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out],
                          stdin=subprocess.PIPE)
    W, H = 1834, 1028
    f = 0
    while True:
        raw = ff.stdout.read(W*H*3)
        if not raw or len(raw) < W*H*3: break
        img = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
        for (tid, u, v, team) in byframe.get(f, []):
            col = (255, 200, 60) if team == "altra" else (60, 150, 255)
            cv2.circle(img, (int(u), int(v)), 24, col, 4)
            cv2.circle(img, (int(u), int(v)), 4, col, -1)
        fo.stdin.write(img.tobytes())
        f += 1
    ff.stdout.close(); ff.wait(); fo.stdin.close(); fo.wait()
    print("fatto ->", out)


if __name__ == "__main__":
    main()
