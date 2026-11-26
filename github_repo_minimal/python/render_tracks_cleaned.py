#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Demo tracking v2: esclude staff/arbitri/fotografi e rimuove i doppioni vicini."""
import cv2, json, os, subprocess
import numpy as np
from collections import Counter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
# track non-giocatore confermati a video (arbitri / panchine / fotografi / staff)
EXCLUDE = {1, 11, 83, 84,          # arbitri
           23, 51, 58,             # allenatori
           94, 113, 106,           # fotografi
           17, 40, 104, 120, 21,   # staff / panchina
           62}                     # track fantasma (sotto il canestro)


def main():
    tracks = [t for t in json.load(open(os.path.join(HERE, "data", "tracks.json"))) if t["id"] not in EXCLUDE]
    LEN = {t["id"]: t["n"] for t in tracks}
    byframe = {}
    for t in tracks:
        for p in t["pts"]:
            byframe.setdefault(int(p[0]), []).append((t["id"], p[1], p[2]))
    # dedupe per frame: se due track sono entro 50px, tieni quello piu' lungo
    counts = Counter()
    for f, lst in byframe.items():
        lst = sorted(lst, key=lambda z: -LEN[z[0]])
        kept = []
        for tid, u, v in lst:
            if all(np.hypot(u-a, v-b) > 50 for _, a, b in kept):
                kept.append((tid, u, v))
        byframe[f] = kept
        counts[len(kept)] += 1

    src = os.path.join(HERE, "video", "Sequenza 01_1.mp4")
    out = os.path.join(HERE, "tracking_demo2.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", src,
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    fo = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", "1834x1028", "-r", "60", "-i", "-", "-i", src,
                           "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "20",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
    W, H = 1834, 1028
    f = 0
    while True:
        raw = ff.stdout.read(W*H*3)
        if not raw or len(raw) < W*H*3: break
        img = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
        for (tid, u, v) in byframe.get(f, []):
            col = (255, 200, 60)
            cv2.circle(img, (int(u), int(v)), 24, col, 4)
            cv2.circle(img, (int(u), int(v)), 4, col, -1)
        fo.stdin.write(img.tobytes())
        f += 1
    ff.stdout.close(); ff.wait(); fo.stdin.close(); fo.wait()
    print("fatto ->", out)
    print("distribuzione n. track per frame:", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
