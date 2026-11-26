#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Traccia le persone rilevate (identita' libere) nello spazio stabilizzato (frame 0),
con modello di velocita' (tipo SORT semplificato). Salva tracks.json.
"""
import cv2, json, os, math
import numpy as np
from scipy.optimize import linear_sum_assignment

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
N = 488
GATE = 70.0
MAX_AGE = 20


def jersey_dark(frame, box):
    x1, y1, x2, y2 = box[:4]
    w, h = x2-x1, y2-y1
    if w < 8 or h < 20: return None
    roi = frame[max(0, int(y1+0.12*h)):int(y1+0.55*h), max(0, int(x1+0.22*w)):int(x1+0.78*w)]
    if roi.size == 0: return None
    v = roi.reshape(-1, 3).mean(axis=0)
    return (0.114*v[0]+0.587*v[1]+0.299*v[2]) < 95


def main():
    det = json.load(open(os.path.join(HERE, "data", "detections.json"), encoding="utf-8"))["frames"]
    M = np.load(os.path.join(HERE, "data", "camera_motion.npz"))["M"]
    Minv = [np.linalg.inv(M[f]) for f in range(N)]
    cap = cv2.VideoCapture(os.path.join(HERE, "video", "Sequenza 01_1.mp4"))
    frames = []
    for i in range(N):
        ok, fr = cap.read()
        if not ok: break
        frames.append(fr)
    cap.release()

    # rilevazioni in spazio frame0 (stabilizzato) + dark flag
    obs = []
    for f in range(N):
        pts = np.array([[(b[0]+b[2])/2, b[3]] for b in det[f]["persons"]], float).reshape(-1, 1, 2)
        w = cv2.perspectiveTransform(pts.astype(np.float32), M[f]).reshape(-1, 2) if len(pts) else np.zeros((0, 2))
        dk = [jersey_dark(frames[f], b) for b in det[f]["persons"]]
        obs.append((w, dk))

    tracks = {}          # id -> dict(pos, vel, last, hist)
    nid = 0
    for f in range(N):
        W, DK = obs[f]
        # previsione
        ids = [i for i, t in tracks.items() if f - t["last"] <= MAX_AGE]
        preds, pids = [], []
        for i in ids:
            t = tracks[i]
            dt = f - t["last"]
            preds.append(t["pos"] + t["vel"]*dt)
            pids.append(i)
        if len(W) and len(preds):
            D = np.linalg.norm(W[:, None, :]-np.array(preds)[None, :, :], axis=2)
            r, c = linear_sum_assignment(D)
            assigned = set()
            for ri, ci in zip(r, c):
                if D[ri, ci] < GATE:
                    tid = pids[ci]; t = tracks[tid]
                    old = t["pos"].copy()
                    t["vel"] = (W[ri]-old)/max(1, f-t["last"])
                    t["pos"] = W[ri].copy(); t["last"] = f
                    bb = det[f]["persons"][ri][:4]
                    t["hist"].append((f, W[ri][0], W[ri][1], bb[0], bb[1], bb[2], bb[3]))
                    if DK[ri] is not None: t["dark_votes"].append(DK[ri])
                    assigned.add(ri)
            new_dets = [i for i in range(len(W)) if i not in assigned]
        else:
            new_dets = list(range(len(W)))
        for ri in new_dets:
            tracks[nid] = {"pos": W[ri].copy(), "vel": np.zeros(2), "last": f,
                           "hist": [(f, W[ri][0], W[ri][1], det[f]["persons"][ri][0], det[f]["persons"][ri][1], det[f]["persons"][ri][2], det[f]["persons"][ri][3])],
                           "dark_votes": ([DK[ri]] if DK[ri] is not None else [])}
            nid += 1

    # ---- cucitura dei track interrotti (stesso giocatore perso e ripreso) ----
    segs = [{"id": i, "h": sorted(t["hist"]), "dark_votes": t["dark_votes"]}
            for i, t in tracks.items() if len(t["hist"]) >= 20]
    merged = True
    while merged:
        merged = False
        best = None
        for a in range(len(segs)):
            for b in range(len(segs)):
                if a == b: continue
                A, B = segs[a], segs[b]
                if A["h"][-1][0] >= B["h"][0][0]: continue          # A deve finire prima di B
                gap = B["h"][0][0]-A["h"][-1][0]
                if gap > 45: continue
                d = math.hypot(A["h"][-1][1]-B["h"][0][1], A["h"][-1][2]-B["h"][0][2])
                if d > 140: continue
                cost = gap + d*0.3
                if best is None or cost < best[0]: best = (cost, a, b)
        if best:
            _, a, b = best
            segs[a]["h"] = sorted(segs[a]["h"]+segs[b]["h"])
            segs[a]["dark_votes"] += segs[b]["dark_votes"]
            del segs[b]
            merged = True
    tracks = {s["id"]: {"hist": s["h"], "dark_votes": s["dark_votes"]} for s in segs}

    # converti in pixel originali e salva
    out = []
    for tid, t in tracks.items():
        if len(t["hist"]) < 60: continue          # tieni solo i track lunghi
        dark = bool(sum(t["dark_votes"]) > len(t["dark_votes"])/2) if t["dark_votes"] else None
        pts = []
        for (f, u0, v0, bx1, by1, bx2, by2) in t["hist"]:
            q = cv2.perspectiveTransform(np.array([[[u0, v0]]], np.float32), Minv[f]).reshape(2)
            pts.append([f, float(q[0]), float(q[1]), bx1, by1, bx2, by2])
        out.append({"id": tid, "n": len(pts), "dark": dark,
                    "team": ("Trentino" if dark else "altra") if dark is not None else "?",
                    "pts": pts})
    out.sort(key=lambda t: -t["n"])
    json.dump(out, open(os.path.join(HERE, "data", "tracks.json"), "w"))
    print(f"track lunghi: {len(out)}")
    for t in out[:20]:
        xs = [p[1] for p in t["pts"]]; ys = [p[2] for p in t["pts"]]
        print(f"  id{t['id']:3d} n={t['n']:3d} dark={t['dark']}  centroide=({np.mean(xs):4.0f},{np.mean(ys):4.0f})")


if __name__ == "__main__":
    main()
