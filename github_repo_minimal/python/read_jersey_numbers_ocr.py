#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Legge il numero di maglia di ogni track con voto di maggioranza su piu' frame."""
import cv2, json, os
import numpy as np
import easyocr

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
VALID = {1, 2, 3, 5, 6, 7, 10, 16, 17, 21, 22, 25, 30, 31, 33, 55, 68, 26, 27, 4, 8, 9, 11, 12, 13, 14, 15, 18, 19, 20, 23, 24, 0}


def torso(fr, x1, y1, x2, y2):
    w, h = x2-x1, y2-y1
    ax1, ax2 = int(x1+0.24*w), int(x1+0.76*w)
    ay1, ay2 = int(y1+0.10*h), int(y1+0.55*h)
    return fr[max(0, ay1):ay2, max(0, ax1):ax2]


def main():
    reader = easyocr.Reader(['en'], gpu=False, verbose=False)
    tracks = json.load(open(os.path.join(HERE, "data", "tracks.json")))
    cap = cv2.VideoCapture(os.path.join(HERE, "video", "Sequenza 01_1.mp4"))
    frames = []
    for i in range(404):
        ok, f = cap.read()
        if not ok: break
        frames.append(f)
    cap.release()
    out = {}
    for t in tracks:
        pts = t["pts"]
        cand = sorted(pts, key=lambda p: -((p[5]-p[3])*(p[6]-p[4])))
        sample = []
        for p in cand:
            if all(abs(p[0]-c[0]) > 12 for c in sample):
                sample.append(p)
            if len(sample) >= 22: break
        votes = {}
        darks = []
        for p in sample:
            f, x1, y1, x2, y2 = int(p[0]), int(p[3]), int(p[4]), int(p[5]), int(p[6])
            c = torso(frames[f], x1, y1, x2, y2)
            if c.size == 0 or c.shape[0] < 30: continue
            g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY)
            darks.append(float(np.median(g)))
            c2 = cv2.resize(c, None, fx=2.6, fy=2.6)
            g2 = cv2.GaussianBlur(cv2.cvtColor(c2, cv2.COLOR_BGR2GRAY), (3, 3), 0)
            try:
                res = reader.readtext(g2, detail=0, allowlist='0123456789')
            except Exception:
                res = []
            for txt in res:
                for tok in str(txt).split():
                    if tok.isdigit():
                        n = int(tok)
                        if n in VALID: votes[n] = votes.get(n, 0)+1
        num = max(votes.items(), key=lambda kv: kv[1])[0] if votes else None
        dark = (np.median(darks) < 110) if darks else None
        out[str(t["id"])] = {"num": num, "votes": votes, "dark": bool(dark) if dark is not None else None, "n": t["n"]}
        print(f"track {t['id']:3d} n={t['n']:3d} dark={dark} num={num}  votes={sorted(votes.items(), key=lambda kv:-kv[1])[:4]}", flush=True)
    json.dump(out, open(os.path.join(HERE, "data", "track_numbers.json"), "w"))


if __name__ == "__main__":
    main()
