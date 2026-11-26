#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Calcola le posizioni dei giocatori in coordinate-campo (metri) usando
l'omografia calibrata H_court (campo->pixel) e le posizioni stabilizzate (frame0)."""
import json, os, cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
EX = {1, 11, 83, 84, 23, 51, 58, 94, 113, 106, 17, 40, 104, 120, 21, 62}
ASSIGN = {6: "ELLIS", 7: "TONUT", 3: "LAMB", 4: "CALE", 50: "CALE", 0: "NIANG",
          10: "MAWUGBE", 85: "LAMB", 5: "MANNION", 128: "MANNION",
          70: "SHIELDS", 2: "LEDAY", 129: "LEDAY", 8: "RICCI", 77: "RICCI"}


def main():
    H = np.load(os.path.join(HERE, "calibration", "H_court.npy"))      # campo(m) -> pixel(frame0)
    Hi = np.linalg.inv(H)
    M = np.load(os.path.join(HERE, "data", "camera_motion.npz"))["M"]

    def toc(u, v):
        d = Hi[2, 0]*u + Hi[2, 1]*v + Hi[2, 2]
        return ((Hi[0, 0]*u + Hi[0, 1]*v + Hi[0, 2])/d, (Hi[1, 0]*u + Hi[1, 1]*v + Hi[1, 2])/d)

    raw = {}
    for t in json.load(open(os.path.join(HERE, "data", "tracks.json"))):
        if t["id"] in EX: continue
        nm = ASSIGN.get(t["id"])
        if not nm: continue
        for p in t["pts"]:
            f = int(p[0]); name = nm
            if t["id"] == 3 and f >= 178: name = "MANNION"
            if t["id"] == 70 and f >= 360: name = None
            if not name: continue
            q = cv2.perspectiveTransform(np.array([[[p[1], p[2]]]], np.float32), M[f]).reshape(2)
            raw.setdefault(name, {})[f] = toc(float(q[0]), float(q[1]))

    # lisciatura (media mobile) + leggero fill
    out = {}
    for name, d in raw.items():
        fs = sorted(d); arr = np.array([d[f] for f in fs])
        k = 7
        for i, f in enumerate(fs):
            a = arr[max(0, i-k//2):i+k//2+1]
            out.setdefault(name, {})[f] = (float(a[:, 0].mean()), float(a[:, 1].mean()))
    json.dump(out, open(os.path.join(HERE, "data", "court_pos.json"), "w"))
    xs = [v[0] for d in out.values() for v in d.values()]
    ys = [v[1] for d in out.values() for v in d.values()]
    print("court_pos (m): x[%.1f,%.1f]  y[%.1f,%.1f]" % (min(xs), max(xs), min(ys), max(ys)))


if __name__ == "__main__":
    main()
