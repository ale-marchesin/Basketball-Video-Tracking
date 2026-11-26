#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Overlay con:
  - anello sotto i piedi di ogni giocatore (bordo NERO = Aquila/Trentino, bordo ROSSO = Milano)
  - interno leggermente velato del colore squadra
  - nome del giocatore (per i track riconosciuti)
Il colore squadra e' stimato frame-per-frame dal colore della maglia.
"""
import cv2, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
EXCLUDE = {1, 11, 83, 84, 23, 51, 58, 94, 113, 106, 17, 40, 104, 120, 21, 62}
# nomi riconosciuti (track id -> cognome)
NAMES = {3: "LAMB", 0: "CALE", 6: "ELLIS", 5: "MANNION", 7: "TONUT", 70: "LEDAY",
         128: "CAUSEUR", 2: "SHIELDS", 50: "MAWUGBE", 9: "MIROTIC"}
TRENTINO = (25, 25, 25)      # bordo nero (BGR)
MILANO   = (40, 40, 230)     # bordo rosso
TINT_TR  = (60, 60, 60)
TINT_MI  = (60, 60, 230)


def jersey_v(fr, box):
    x1, y1, x2, y2 = [int(v) for v in box[:4]]
    w, h = x2-x1, y2-y1
    if w < 10 or h < 25: return None
    roi = fr[max(0, int(y1+0.10*h)):int(y1+0.48*h), max(0, int(x1+0.32*w)):int(x1+0.68*w)]
    if roi.size < 40: return None
    Z = roi.reshape(-1, 3).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
    try:
        _, lab, cen = cv2.kmeans(Z, 2, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    except Exception:
        return None
    c = cen[np.bincount(lab.flatten(), minlength=2).argmax()]
    return float(0.114*c[0]+0.587*c[1]+0.299*c[2])


def main():
    tracks = [t for t in json.load(open(os.path.join(HERE, "data", "tracks.json"))) if t["id"] not in EXCLUDE]
    LEN = {t["id"]: t["n"] for t in tracks}
    byframe = {}
    for t in tracks:
        for p in t["pts"]:
            byframe.setdefault(int(p[0]), []).append((t["id"], p[1], p[2], p[3], p[4], p[5], p[6]))
    src = os.path.join(HERE, "video", "Sequenza 01_1.mp4")
    cap = cv2.VideoCapture(src)
    frames = []
    while True:
        ok, f = cap.read()
        if not ok: break
        frames.append(f)
    cap.release()

    def draw(img, f):
        ov = img.copy()
        lst = byframe.get(f, [])
        lst = sorted(lst, key=lambda z: -LEN[z[0]])
        kept = []
        for (tid, u, v, x1, y1, x2, y2) in lst:
            if all(np.hypot(u-a, v-b) > 50 for _, a, b, _, _, _, _ in kept):
                kept.append((tid, u, v, x1, y1, x2, y2))
        for (tid, u, v, x1, y1, x2, y2) in kept:
            V = jersey_v(frames[f], (x1, y1, x2, y2))
            trentino = (V is not None and V < 120)
            border = TRENTINO if trentino else MILANO
            tint = TINT_TR if trentino else TINT_MI
            c = (int(u), int(v))
            R = 30
            cv2.circle(ov, c, R, tint, -1)                 # interno velato
            cv2.circle(ov, c, R, (255, 255, 255), 1)       # sottile contorno bianco
            cv2.circle(ov, c, R, border, 5)                # bordo squadra
            name = NAMES.get(tid)
            if name:
                (tw, th), _ = cv2.getTextSize(name, cv2.FONT_HERSHEY_SIMPLEX, 0.62, 2)
                org = (c[0]-tw//2, c[1]+R+th+6)
                cv2.rectangle(ov, (org[0]-5, org[1]-th-4), (org[0]+tw+5, org[1]+5), (15, 15, 15), -1)
                cv2.putText(ov, name, org, cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 255, 255), 2)
        return ov

    TEST = os.environ.get("TESTFRAMES")
    if TEST:
        for f in [int(x) for x in TEST.split(",")]:
            if f < len(frames):
                cv2.imwrite(os.path.join(HERE, f"named_{f}.png"), draw(frames[f].copy(), f))
        print("test frames scritti")
        return

    out = os.path.join(HERE, "tracking_named.mp4")
    import subprocess
    fo = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", "1834x1028", "-r", "60", "-i", "-", "-i", src,
                           "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "18",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
    for f in range(len(frames)):
        fo.stdin.write(draw(frames[f], f).tobytes())
    fo.stdin.close(); fo.wait()
    print("fatto ->", out)


if __name__ == "__main__":
    main()
