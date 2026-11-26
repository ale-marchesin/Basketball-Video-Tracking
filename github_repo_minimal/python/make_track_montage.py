#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Crea fogli con i ritagli dei giocatori per ogni track, per leggere i numeri."""
import cv2, json, os
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
OUT = os.path.join(HERE, "tracks_montage")
os.makedirs(OUT, exist_ok=True)


def main():
    tracks = json.load(open(os.path.join(HERE, "data", "tracks.json")))
    cap = cv2.VideoCapture(os.path.join(HERE, "video", "Sequenza 01_1.mp4"))
    frames = []
    for i in range(404):
        ok, fr = cap.read()
        if not ok: break
        frames.append(fr)
    cap.release()

    H_TILE = 150
    for t in tracks[:26]:
        pts = t["pts"]
        # scegli fino a 8 crop: box grandi e distribuiti nel tempo
        cand = sorted(pts, key=lambda p: -((p[5]-p[3])*(p[6]-p[4])))
        chosen = []
        for p in cand:
            if all(abs(p[0]-c[0]) > 25 for c in chosen):
                chosen.append(p)
            if len(chosen) == 8: break
        chosen.sort(key=lambda p: p[0])
        tiles = []
        for p in chosen:
            f, u, v, x1, y1, x2, y2 = int(p[0]), p[1], p[2], int(p[3]), int(p[4]), int(p[5]), int(p[6])
            m = 8
            x1, y1 = max(0, x1-m), max(0, y1-m)
            x2, y2 = min(frames[f].shape[1], x2+m), min(frames[f].shape[0], y2+m)
            crop = frames[f][y1:y2, x1:x2]
            if crop.size == 0: continue
            sc = H_TILE/crop.shape[0]
            crop = cv2.resize(crop, (int(crop.shape[1]*sc), H_TILE))
            crop = cv2.copyMakeBorder(crop, 0, 22, 0, 4, cv2.BORDER_CONSTANT, value=(20, 20, 20))
            cv2.putText(crop, f"f{f}", (4, H_TILE+16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 220, 255), 1)
            tiles.append(crop)
        if not tiles: continue
        w = sum(t.shape[1] for t in tiles); h = max(t.shape[0] for t in tiles)
        sheet = np.full((h+34, max(w, 900), 3), 25, np.uint8)
        x = 0
        for tl in tiles:
            sheet[34:34+tl.shape[0], x:x+tl.shape[1]] = tl; x += tl.shape[1]
        lab = f"TRACK id={t['id']}  team={t['team']}  n={t['n']}"
        cv2.putText(sheet, lab, (6, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 240, 255), 2)
        cv2.imwrite(os.path.join(OUT, f"track_{t['id']:03d}.png"), sheet)
    print("scritti in", OUT)


if __name__ == "__main__":
    main()
