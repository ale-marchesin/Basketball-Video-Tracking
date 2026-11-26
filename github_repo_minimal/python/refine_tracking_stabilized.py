#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tracking v3 (accurato):
  - le rilevazioni YOLO vengono portate nello spazio del frame 0 (video stabilizzato);
  - si stima UNA trasformazione globale CSV -> frame0 con matching iterativo robusto
    (vincolo squadra da colore maglia);
  - per ogni frame ogni giocatore viene assegnato alla persona rilevata piu' vicina;
  - le posizioni finali sono riportate nei pixel del frame originale.
Output: refined_tracking.json
"""
import cv2, json, os, math
import numpy as np
from scipy.optimize import linear_sum_assignment

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
VIDEO = os.path.join(HERE, "video", "Sequenza 01_1.mp4")
N = 404
THR = 90.0


def jersey_dark(frame, box):
    x1, y1, x2, y2 = box[:4]
    w, h = x2-x1, y2-y1
    if w < 8 or h < 20: return None
    roi = frame[max(0, int(y1+0.12*h)):int(y1+0.55*h), max(0, int(x1+0.22*w)):int(x1+0.78*w)]
    if roi.size == 0: return None
    v = roi.reshape(-1, 3).mean(axis=0)
    return (0.114*v[0]+0.587*v[1]+0.299*v[2]) < 95


def main():
    track = json.load(open(os.path.join(HERE, "data", "tracking_data.json"), encoding="utf-8"))
    det = json.load(open(os.path.join(HERE, "data", "detections.json"), encoding="utf-8"))["frames"]
    M = np.load(os.path.join(HERE, "data", "camera_motion.npz"))["M"]
    names = list(track["players"].keys())
    team_dark = {n: track["players"][n]["team"] == "Trentino" for n in names}

    cap = cv2.VideoCapture(VIDEO); frames = []
    for i in range(N):
        ok, fr = cap.read()
        if not ok: break
        frames.append(fr)
    cap.release()

    # rilevazioni nello spazio frame0 + squadra
    D0 = []   # per frame: array (u,v) e lista dark
    for f in range(N):
        darks = [jersey_dark(frames[f], b) for b in det[f]["persons"]]
        pts = np.array([[(b[0]+b[2])/2, b[3]] for b in det[f]["persons"]], float).reshape(-1, 1, 2)
        if len(pts):
            w = cv2.perspectiveTransform(pts.astype(np.float32), M[f]).reshape(-1, 2)
        else:
            w = np.zeros((0, 2))
        D0.append((w, darks))

    def apply(H, P):
        P = np.asarray(P, float).reshape(-1, 1, 2)
        return cv2.perspectiveTransform(P.astype(np.float32), H.astype(np.float32)).reshape(-1, 2)

    # --- bootstrap similarita' al frame 0 ---
    P0 = np.array([[track["players"][n]["x"][0], track["players"][n]["y"][0]] for n in names], float)
    Q0 = D0[0][0]
    best = (1e18, 1.0, 0.0)
    Pc, Qc = P0-P0.mean(0), Q0-Q0.mean(0)
    for th in np.radians(np.arange(0, 360, 1)):
        c, s = math.cos(th), math.sin(th); R = np.array([[c, -s], [s, c]])
        PR = Pc @ R.T
        for sc in np.linspace(0.4, 1.4, 51):
            Dm = np.linalg.norm((PR*sc)[:, None, :]-Qc[None, :, :], axis=2)
            r, cc = linear_sum_assignment(Dm)
            if Dm[r, cc].sum() < best[0]: best = (Dm[r, cc].sum(), sc, th)
    sc, th = best[1], best[2]
    c, s = math.cos(th), math.sin(th); R = np.array([[c, -s], [s, c]])
    Pt = (P0-P0.mean(0)) @ R.T*sc + Q0.mean(0)
    Dm = np.linalg.norm(Pt[:, None, :]-Q0[None, :, :], axis=2)
    r, cc = linear_sum_assignment(Dm)
    A, _ = cv2.findHomography(P0[r].astype(np.float32), Q0[cc].astype(np.float32), cv2.RANSAC, 60.0)
    if A is None: A = np.eye(3)
    print(f"bootstrap scala={sc:.2f} rot={math.degrees(th):.0f}")

    # --- refine globale su tutti i frame ---
    for it in range(4):
        src, dst = [], []
        for f in range(N):
            q, darks = D0[f]
            if len(q) == 0: continue
            for n in names:
                x, y = track["players"][n]["x"][f], track["players"][n]["y"][f]
                if x is None: continue
                p = apply(A, [[x, y]])[0]
                bd, bi = 1e9, -1
                for i, (u, v) in enumerate(q):
                    if darks[i] is not None and darks[i] != team_dark[n]: continue
                    dd = math.hypot(u-p[0], v-p[1])
                    if dd < bd: bd, bi = dd, i
                if bi >= 0 and bd < THR:
                    src.append([x, y]); dst.append(q[bi])
        An, mask = cv2.findHomography(np.array(src, np.float32), np.array(dst, np.float32), cv2.RANSAC, 40.0)
        if An is not None: A = An
        print(f"  refine {it}: pairs={len(src)} inliers={int(mask.sum()) if mask is not None else 0}")

    # --- assegna identita' e salva posizioni nei pixel originali ---
    Minv = [np.linalg.inv(M[f]) for f in range(N)]
    out = {"players": {n: {"u": [None]*N, "v": [None]*N, "conf": [0.0]*N} for n in names},
           "ball": {"u": [None]*N, "v": [None]*N, "det": [0]*N}}
    ok_cnt = 0
    for f in range(N):
        q, darks = D0[f]
        qo = apply(Minv[f], q) if len(q) else q          # detections in pixel originali
        used = set()
        for n in names:
            x, y = track["players"][n]["x"][f], track["players"][n]["y"][f]
            if x is None: continue
            p = apply(A, [[x, y]])[0]                     # frame0 space
            bd, bi = 1e9, -1
            for i, (u, v) in enumerate(q):
                if i in used: continue
                if darks[i] is not None and darks[i] != team_dark[n]: continue
                dd = math.hypot(u-p[0], v-p[1])
                if dd < bd: bd, bi = dd, i
            if bi >= 0 and bd < 80:
                used.add(bi)
                out["players"][n]["u"][f] = float(qo[bi][0]); out["players"][n]["v"][f] = float(qo[bi][1])
                out["players"][n]["conf"][f] = 1.0; ok_cnt += 1
            else:
                po = apply(Minv[f], p.reshape(1, 2))[0]
                out["players"][n]["u"][f] = float(po[0]); out["players"][n]["v"][f] = float(po[1])
                out["players"][n]["conf"][f] = 0.25
        # palla
        bx, by = track["ball"]["x"][f], track["ball"]["y"][f]
        pb = apply(A, [[bx, by]])[0]
        pb_o = apply(Minv[f], pb.reshape(1, 2))[0]
        h, w = frames[f].shape[:2]
        x0, x1 = int(max(0, pb_o[0]-150)), int(min(w, pb_o[0]+150))
        y0, y1 = int(max(0, pb_o[1]-150)), int(min(h, pb_o[1]+150))
        bfound = None
        if x1-x0 > 10 and y1-y0 > 10:
            hsv = cv2.cvtColor(frames[f][y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
            m = cv2.inRange(hsv, (5, 120, 120), (28, 255, 255))
            cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            bs = 0
            for ct in cnts:
                a = cv2.contourArea(ct)
                if a < 20 or a > 2500: continue
                Mm = cv2.moments(ct)
                if Mm["m00"] == 0: continue
                px, py = Mm["m10"]/Mm["m00"]+x0, Mm["m01"]/Mm["m00"]+y0
                s2 = a/(1+math.hypot(px-pb_o[0], py-pb_o[1]))
                if s2 > bs: bs, bfound = s2, (px, py)
        if bfound: out["ball"]["u"][f], out["ball"]["v"][f], out["ball"]["det"][f] = bfound[0], bfound[1], 1
        else: out["ball"]["u"][f], out["ball"]["v"][f] = float(pb_o[0]), float(pb_o[1])
        if f % 80 == 0: print(f"  frame {f}", flush=True)
    json.dump(out, open(os.path.join(HERE, "data", "refined_tracking.json"), "w"))
    print(f"agganciati: {100*ok_cnt/(N*10):.0f}%  palla rilevata:{sum(out['ball']['det'])}/{N}")


if __name__ == "__main__":
    main()
