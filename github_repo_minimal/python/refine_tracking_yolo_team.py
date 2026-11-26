#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tracking v2: rilevamento YOLO + colore maglia (squadra) + CSV come prior di posizione.
Produce refined_tracking.json con posizioni pixel accurate per i 10 giocatori e la palla.
"""
import cv2, json, os, math
import numpy as np
from scipy.optimize import linear_sum_assignment

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
VIDEO = os.path.join(HERE, "video", "Sequenza 01_1.mp4")
N = 404
MATCH_R = 120.0     # px
SNAP_R = 90.0       # px
TEAM_OF = {}        # nome -> squadra (dal CSV)


def jersey_dark(frame, box):
    """True se la maglia e' scura (Trentino)."""
    x1, y1, x2, y2 = box[:4]
    w, h = x2-x1, y2-y1
    if w < 8 or h < 20: return None
    rx1, rx2 = int(x1+0.22*w), int(x1+0.78*w)
    ry1, ry2 = int(y1+0.12*h), int(y1+0.55*h)
    roi = frame[max(0, ry1):ry2, max(0, rx1):rx2]
    if roi.size == 0: return None
    v = roi.reshape(-1, 3).mean(axis=0)          # BGR
    lum = 0.114*v[0]+0.587*v[1]+0.299*v[2]
    return lum < 95


def feet(box):
    return ((box[0]+box[2])/2.0, box[3])


def apply(H, x, y):
    d = H[2, 0]*x+H[2, 1]*y+H[2, 2]
    return ((H[0, 0]*x+H[0, 1]*y+H[0, 2])/d, (H[1, 0]*x+H[1, 1]*y+H[1, 2])/d)


def assign_team(pts, dets, dark):
    """assegna i punti CSV (della squadra con maglia scura=dark) alle rilevazioni."""
    cand = list(range(len(dets)))
    out = {}
    used = set()
    order = sorted(pts, key=lambda kv: 0)
    # greedy: per ogni punto, la rilevazione piu' vicina non usata
    for name, (px, py, tu, tv) in pts:
        best, bd, bi = None, 1e9, -1
        for i in cand:
            if i in used: continue
            u, v = dets[i]
            dd = math.hypot(u-px, v-py)
            if dd < bd: bd, best, bi = dd, (u, v), i
        if best and bd < MATCH_R:
            used.add(bi); out[name] = best
    return out, used


def main():
    track = json.load(open(os.path.join(HERE, "data", "tracking_data.json"), encoding="utf-8"))
    det = json.load(open(os.path.join(HERE, "data", "detections.json"), encoding="utf-8"))["frames"]
    names = list(track["players"].keys())
    for n in names: TEAM_OF[n] = track["players"][n]["team"]
    cap = cv2.VideoCapture(VIDEO)
    frames = []
    for i in range(N):
        ok, fr = cap.read()
        if not ok: break
        frames.append(fr)
    cap.release()

    # --- classifica squadra di ogni rilevazione per frame ---
    det_team = []   # lista di (u,v,dark?) per frame
    for f in range(N):
        lst = []
        for b in det[f]["persons"]:
            u, v = feet(b)
            dd = jersey_dark(frames[f], b)
            lst.append((u, v, dd))
        det_team.append(lst)

    # --- bootstrap frame 0: stima scala/rot via similarita' globale ---
    P = np.array([[track["players"][n]["x"][0], track["players"][n]["y"][0]] for n in names], float)
    Q = np.array([[u, v] for u, v, _ in det_team[0]], float)
    best = (1e18, 1.0, 0.0)
    Pc, Qc = P-P.mean(0), Q-Q.mean(0)
    for th in np.radians(np.arange(0, 360, 1)):
        c, s = math.cos(th), math.sin(th); R = np.array([[c, -s], [s, c]])
        PR = Pc @ R.T
        for sc in np.linspace(0.4, 1.4, 51):
            D = np.linalg.norm((PR*sc)[:, None, :]-Qc[None, :, :], axis=2)
            r, cc = linear_sum_assignment(D); cost = D[r, cc].sum()
            if cost < best[0]: best = (cost, sc, th)
    sc, th = best[1], best[2]
    c, s = math.cos(th), math.sin(th); R = np.array([[c, -s], [s, c]])
    Pt = (P-P.mean(0)) @ R.T*sc + Q.mean(0)
    D = np.linalg.norm(Pt[:, None, :]-Q[None, :, :], axis=2)
    r, cc = linear_sum_assignment(D)
    Hm, _ = cv2.findHomography(P[r].astype(np.float32), Q[cc].astype(np.float32), cv2.RANSAC, 50.0)
    Hprev = Hm if Hm is not None else np.eye(3)
    print(f"bootstrap: scala={sc:.2f} rot={math.degrees(th):.0f}deg")

    out = {"players": {n: {"u": [None]*N, "v": [None]*N, "conf": [0.0]*N} for n in names},
           "ball": {"u": [None]*N, "v": [None]*N, "det": [0]*N}}
    matched_tot = 0
    for f in range(N):
        D = det_team[f]
        csv = {n: (track["players"][n]["x"][f], track["players"][n]["y"][f]) for n in names}
        # predizione con l'omografia precedente
        pred = {n: apply(Hprev, *csv[n]) for n in names if csv[n][0] is not None}
        # matching con vincolo squadra
        used = set(); pairs_src = []; pairs_dst = []
        order = sorted(pred.items(), key=lambda kv: 0)
        for n, (px, py) in order:
            dark = TEAM_OF[n] == "Trentino"
            best, bd, bi = None, MATCH_R, -1
            for i, (u, v, dk) in enumerate(D):
                if i in used: continue
                if dk is not None and dk != dark: continue     # vincolo maglia
                dd = math.hypot(u-px, v-py)
                if dd < bd: bd, best, bi = dd, (u, v), i
            if best is not None:
                used.add(bi); pairs_src.append(csv[n]); pairs_dst.append(best)
                out["players"][n]["u"][f], out["players"][n]["v"][f] = best
                out["players"][n]["conf"][f] = 1.0
            else:
                out["players"][n]["u"][f], out["players"][n]["v"][f] = px, py
                out["players"][n]["conf"][f] = 0.3
        if len(pairs_src) >= 4:
            Hn, _ = cv2.findHomography(np.array(pairs_src, np.float32),
                                       np.array(pairs_dst, np.float32), cv2.RANSAC, 45.0)
            if Hn is not None: Hprev = Hn
        matched_tot += sum(1 for n in names if out["players"][n]["conf"][f] == 1.0)
        # palla: arancione vicino alla previsione
        bx, by = track["ball"]["x"][f], track["ball"]["y"][f]
        pbx, pby = apply(Hprev, bx, by)
        h, w = frames[f].shape[:2]
        x0, x1 = int(max(0, pbx-150)), int(min(w, pbx+150))
        y0, y1 = int(max(0, pby-150)), int(min(h, pby+150))
        best = None; bs = 0
        if x1-x0 > 10 and y1-y0 > 10:
            hsv = cv2.cvtColor(frames[f][y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
            m = cv2.inRange(hsv, (5, 110, 120), (26, 255, 255))
            cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for ct in cnts:
                a = cv2.contourArea(ct)
                if a < 20 or a > 3000: continue
                M = cv2.moments(ct)
                if M["m00"] == 0: continue
                px, py = M["m10"]/M["m00"]+x0, M["m01"]/M["m00"]+y0
                sc2 = a/(1+math.hypot(px-pbx, py-pby))
                if sc2 > bs: bs, best = sc2, (px, py)
        if best: out["ball"]["u"][f], out["ball"]["v"][f], out["ball"]["det"][f] = best[0], best[1], 1
        else:    out["ball"]["u"][f], out["ball"]["v"][f] = pbx, pby
        if f % 60 == 0: print(f"  frame {f}", flush=True)
    json.dump(out, open(os.path.join(HERE, "data", "refined_tracking.json"), "w"))
    print(f"match rate: {100*matched_tot/(N*10):.0f}%   palla: {sum(out['ball']['det'])}/{N}")


if __name__ == "__main__":
    main()
