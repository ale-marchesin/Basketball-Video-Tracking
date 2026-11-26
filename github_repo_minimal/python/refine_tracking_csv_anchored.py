#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Step 2: aggancia le rilevazioni ai 10 giocatori e produce un tracking accurato.

Per ogni frame:
  - si predice la posizione dei giocatori dal CSV (omografia di riferimento);
  - si allinea il frame con una omografia robusta (RANSAC) CSV -> piedi rilevati
    (questo corregge la panoramica della camera e l'errore della omografia base);
  - si "aggancia" ogni giocatore alla persona rilevata piu' vicina;
  - la palla viene individuata per colore (arancione) vicino alla posizione prevista.
Output: refined_tracking.json
"""
import cv2, json, os, math
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
H_REF = np.array([0.602653703676051, -0.23363710328340895, 893.8633896999767,
                  -0.005990678751741207, 0.6034924070915653, 567.0429664512284,
                  4.9300998976297604e-05, 4.336113015755319e-05, 1.0]).reshape(3, 3)

MATCH_R = 170.0      # px: raggio di matching iniziale (omografia di riferimento)
SNAP_R = 70.0        # px: raggio per agganciare al rilevamento
N = 404


def apply(H, x, y):
    d = H[2, 0]*x + H[2, 1]*y + H[2, 2]
    return ((H[0, 0]*x + H[0, 1]*y + H[0, 2])/d, (H[1, 0]*x + H[1, 1]*y + H[1, 2])/d)


def pred_feet(det):
    return ((det[0]+det[2])/2.0, det[3])   # centro-basso del box = piedi


def find_ball_orange(frame, cx, cy, win=140):
    """cerca la palla (arancione) vicino a (cx,cy)."""
    h, w = frame.shape[:2]
    x0, x1 = int(max(0, cx-win)), int(min(w, cx+win))
    y0, y1 = int(max(0, cy-win)), int(min(h, cy+win))
    if x1-x0 < 10 or y1-y0 < 10: return (cx, cy, 0.0)
    roi = frame[y0:y1, x0:x1]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (6, 110, 110), (24, 255, 255))   # arancione
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best, bc = None, 0
    for c in cnts:
        a = cv2.contourArea(c)
        if a < 25 or a > 4000: continue
        M = cv2.moments(c)
        if M["m00"] == 0: continue
        px, py = M["m10"]/M["m00"]+x0, M["m01"]/M["m00"]+y0
        d = math.hypot(px-cx, py-cy)
        score = a / (1+d)
        if score > bc: bc, best = score, (px, py, a)
    if best: return best
    return (cx, cy, 0.0)


def main():
    track = json.load(open(os.path.join(HERE, "data", "tracking_data.json"), encoding="utf-8"))
    det = json.load(open(os.path.join(HERE, "data", "detections.json"), encoding="utf-8"))["frames"]
    cap = cv2.VideoCapture(os.path.join(HERE, "video", "Sequenza 01_1.mp4"))
    names = list(track["players"].keys())
    out = {"players": {n: {"u": [None]*N, "v": [None]*N, "conf": [0.0]*N} for n in names},
           "ball": {"u": [None]*N, "v": [None]*N, "det": [0]*N}}
    Hprev = H_REF.copy()
    for f in range(N):
        ok, frame = cap.read()
        if not ok: break
        dets = [pred_feet(d) for d in det[f]["persons"]]
        # predizioni dal CSV (prima grossolane, poi raffinate)
        csv = {n: (track["players"][n]["x"][f], track["players"][n]["y"][f]) for n in names}
        pred = {n: apply(Hprev, *csv[n]) for n in names if csv[n][0] is not None}
        Ht = Hprev
        for _ in range(3):
            src, dst = [], []
            for n, p in pred.items():
                best, bd = None, MATCH_R
                for q in dets:
                    d = math.hypot(q[0]-p[0], q[1]-p[1])
                    if d < bd: bd, best = d, q
                if best is not None:
                    src.append(csv[n]); dst.append(best)
            if len(src) >= 4:
                Hn, _ = cv2.findHomography(np.array(src, np.float32), np.array(dst, np.float32),
                                           cv2.RANSAC, 60.0)
                if Hn is not None: Ht = Hn
            pred = {n: apply(Ht, *csv[n]) for n in names if csv[n][0] is not None}
        used = set()
        for n in names:
            if csv[n][0] is None: continue
            p = apply(Ht, *csv[n])
            best, bd, bi = None, SNAP_R, -1
            for i, q in enumerate(dets):
                if i in used: continue
                d = math.hypot(q[0]-p[0], q[1]-p[1])
                if d < bd: bd, best, bi = d, q, i
            if best is not None:
                used.add(bi)
                out["players"][n]["u"][f], out["players"][n]["v"][f] = best[0], best[1]
                out["players"][n]["conf"][f] = 1.0
            else:
                out["players"][n]["u"][f], out["players"][n]["v"][f] = p
                out["players"][n]["conf"][f] = 0.4
        # palla
        bx, by = track["ball"]["x"][f], track["ball"]["y"][f]
        pbx, pby = apply(Ht, bx, by)
        fx, fy, area = find_ball_orange(frame, pbx, pby)
        if area > 0:
            out["ball"]["u"][f], out["ball"]["v"][f], out["ball"]["det"][f] = fx, fy, 1
        else:
            out["ball"]["u"][f], out["ball"]["v"][f] = pbx, pby
        Hprev = Ht
        if f % 60 == 0: print(f"  frame {f}/{N}", flush=True)
    cap.release()
    json.dump(out, open(os.path.join(HERE, "data", "refined_tracking.json"), "w"))
    snapped = sum(1 for n in names for c in out["players"][n]["conf"] if c == 1.0)
    tot = sum(1 for n in names for c in out["players"][n]["conf"] if c > 0)
    bdet = sum(out["ball"]["det"])
    print(f"fatto. giocatori agganciati: {snapped}/{tot} ({100*snapped/tot:.0f}%)  palla rilevata: {bdet}/{N}")


if __name__ == "__main__":
    main()
