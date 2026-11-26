#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Determina chi ha la palla usando le coordinate CSV (palla e giocatori nello stesso sistema)."""
import json, os, math

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
NAMEMAP = {"Quinn Ellis": "ELLIS", "Myles Cale": "CALE", "Saliou Niang": "NIANG",
           "Anthony Lamb": "LAMB", "Selom Mawugbe": "MAWUGBE", "Stefano Tonut": "TONUT",
           "Nico Mannion": "MANNION", "Leandro Bolmaro": "SHIELDS",
           "Zach LeDay": "LEDAY", "Giampaolo Ricci": "RICCI"}


def main():
    csv = json.load(open(os.path.join(HERE, "data", "tracking_data.json"), encoding="utf-8"))
    players = list(csv["players"].keys())
    ball = csv["ball"]
    N = csv["total_frames"]
    seq = [None]*N
    for f in range(N):
        bx, by = ball["x"][f], ball["y"][f]
        if bx is None: continue
        best, bd = None, 1e18
        for n in players:
            px, py = csv["players"][n]["x"][f], csv["players"][n]["y"][f]
            if px is None: continue
            d = math.hypot(px-bx, py-by)
            if d < bd: bd, best = d, n
        seq[f] = NAMEMAP.get(best, best)
    # rimuovi i tratti troppo corti (rumore) fondendoli col precedente
    runs = []
    cur = seq[0]; start = 0
    for f in range(1, N):
        if seq[f] != cur:
            runs.append([start, f-1, cur]); cur = seq[f]; start = f
    runs.append([start, N-1, cur])
    clean = runs[:]
    changed = True
    while changed:
        changed = False
        for i in range(len(clean)):
            a, b, nm = clean[i]
            if (b-a+1) < 34 and len(clean) > 1:
                if i > 0:
                    clean[i-1][1] = b
                else:
                    clean[i+1][0] = a
                del clean[i]; changed = True; break
    out = [None]*N
    for a, b, nm in clean:
        for f in range(a, b+1):
            if 0 <= f < N: out[f] = nm
    json.dump(out, open(os.path.join(HERE, "data", "possession.json"), "w"))
    print("tratti:", [(a, b, nm) for a, b, nm in clean])


if __name__ == "__main__":
    main()
