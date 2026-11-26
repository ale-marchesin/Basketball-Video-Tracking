#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rileva la palla (arancione) con continuita' temporale e vincolo di vicinanza a un giocatore."""
import cv2, json, os
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root


def main():
    tracks = [t for t in json.load(open(os.path.join(HERE, "data", "tracks.json")))]
    # centro-corpo dei giocatori per frame (dai box)
    body = {}
    for t in tracks:
        for p in t["pts"]:
            f = int(p[0])
            x1, y1, x2, y2 = p[3], p[4], p[5], p[6]
            body.setdefault(f, []).append(((x1+x2)/2.0, (y1+y2)/2.0))

    cap = cv2.VideoCapture(os.path.join(HERE, "video", "Sequenza 01_1.mp4"))
    frames = []
    while True:
        ok, f = cap.read()
        if not ok: break
        frames.append(f)
    cap.release()
    prev = None
    out = []
    for f in range(len(frames)):
        hsv = cv2.cvtColor(frames[f], cv2.COLOR_BGR2HSV)
        m = cv2.inRange(hsv, (4, 120, 110), (26, 255, 255))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cands = []
        for c in cnts:
            a = cv2.contourArea(c)
            if a < 60 or a > 1800: continue
            (x, y), r = cv2.minEnclosingCircle(c)
            if r < 3 or r > 26: continue
            circ = a/(np.pi*r*r+1e-6)
            if circ < 0.5: continue
            # vicino al corpo di un giocatore?
            near = min([np.hypot(x-bx, y-by) for bx, by in body.get(f, [])] or [1e9])
            if near > 150: continue
            cands.append((x, y, r, a*circ, near))
        best = None; bs = -1e9
        for (x, y, r, sc, near) in cands:
            s = sc - near*0.5
            if prev is not None: s -= np.hypot(x-prev[0], y-prev[1])*10
            if s > bs: bs, best = s, (x, y)
        if best is not None:
            prev = best
            out.append({"f": f, "x": round(best[0], 1), "y": round(best[1], 1), "det": 1})
        else:
            out.append({"f": f, "x": None, "y": None, "det": 0})
    json.dump(out, open(os.path.join(HERE, "data", "ball_det.json"), "w"))
    print(f"palla rilevata in {sum(o['det'] for o in out)}/{len(out)} frame")


if __name__ == "__main__":
    main()
