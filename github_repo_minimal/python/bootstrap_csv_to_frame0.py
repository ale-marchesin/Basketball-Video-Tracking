#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bootstrap: trova la trasformazione CSV -> pixel al frame 0 (ricerca similarita' +
ICP + omografia RANSAC), poi verifica disegnando.
"""
import cv2, json, os, math
import numpy as np
from scipy.optimize import linear_sum_assignment

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
VIDEO = os.path.join(HERE, "video", "Sequenza 01_1.mp4")
NAMES = list(json.load(open(os.path.join(HERE, "data", "tracking_data.json")))["players"].keys())


def det_feet(dlist):
    return np.array([[(d[0]+d[2])/2.0, d[3]] for d in dlist], float)


def best_similarity(P, Q):
    """trova similarita' (s,theta,t) che mappa P su Q minimizzando l'assegnamento."""
    cp, cq = P.mean(0), Q.mean(0)
    P0, Q0 = P-cp, Q-cq
    best = (1e18, 1.0, 0.0)
    for th in np.radians(np.arange(0, 360, 2)):
        c, s = math.cos(th), math.sin(th)
        R = np.array([[c, -s], [s, c]])
        PR = P0 @ R.T
        # scala ottimale via minimi quadrati con assegnamento approssimato
        for sc in np.linspace(0.3, 1.3, 41):
            Pt = PR*sc
            D = np.linalg.norm(Pt[:, None, :]-Q0[None, :, :], axis=2)
            r, cc = linear_sum_assignment(D)
            cost = D[r, cc].sum()
            if cost < best[0]:
                best = (cost, sc, th)
    return best[1], best[2], cp, cq


def icp(P, Q, s, th, iters=12):
    cp, cq = P.mean(0), Q.mean(0)
    for _ in range(iters):
        c, si = math.cos(th), math.sin(th)
        R = np.array([[c, -si], [si, c]])
        Pt = (P-cp) @ R.T * s + cq
        D = np.linalg.norm(Pt[:, None, :]-Q[None, :, :], axis=2)
        r, cc = linear_sum_assignment(D)
        A, B = P[r], Q[cc]
        # fit similarita' A->B (Umeyama)
        ca, cb = A.mean(0), B.mean(0)
        H = (B-cb).T @ (A-ca)
        U, S, Vt = np.linalg.svd(H)
        d = np.sign(np.linalg.det(Vt.T @ U.T))
        Rf = Vt.T @ np.diag([1, d]) @ U.T
        s = (S*np.array([1, d])).sum()/ ((A-ca)**2).sum()
        cp = ca - (Rf @ (s*(ca-ca)) if False else (cb - s*(Rf @ (cb-cb))))
        # ricalcola centro: B = s*R*(A-ca)+ c  -> c = cb - s*R*(ca-ca)= cb
        cp, cq = ca, cb
        th = math.atan2(Rf[1, 0], Rf[0, 0])
        # nuovo centro traslazione
        cp, cq = ca, cb
        # salva trasformazione come (s,R,offset)
        off = cb - s*(Rf @ (ca-ca)*0) - s*(Rf @ (ca-ca)) if False else cb
        # semplice: ricostruisci Pt con centro A e riallinea
        cA = A.mean(0)
        def apply(X): return s*(X-cA) @ Rf.T + B.mean(0)
        # aggiorna P,Q per il prossimo giro? no: usa P originale
        cp, cq, th = cA, B.mean(0), th
        # memorizza
    return s, Rf, cA, B.mean(0)


def main():
    track = json.load(open(os.path.join(HERE, "data", "tracking_data.json"), encoding="utf-8"))
    det = json.load(open(os.path.join(HERE, "data", "detections.json"), encoding="utf-8"))["frames"]
    f = 0
    P = []
    for n in NAMES:
        P.append([track["players"][n]["x"][f], track["players"][n]["y"][f]])
    P = np.array(P, float)
    Q = det_feet(det[f]["persons"])
    print("CSV pts", P.shape, " dets", Q.shape)
    s, th, _, _ = best_similarity(P, Q)
    print(f"similarita' iniziale: scala={s:.3f} px/unit  rot={math.degrees(th):.1f} deg")
    # costruisci come homografia semplice (similarita') e refit con RANSAC
    c, si = math.cos(th), math.sin(th)
    R = np.array([[c, -si], [si, c]])
    cp, cq = P.mean(0), Q.mean(0)
    Pt = (P-cp) @ R.T * s + cq
    D = np.linalg.norm(Pt[:, None, :]-Q[None, :, :], axis=2)
    r, cc = linear_sum_assignment(D)
    src = P[r]; dst = Q[cc]
    Hm, mask = cv2.findHomography(src.astype(np.float32), dst.astype(np.float32), cv2.RANSAC, 40.0)
    print("omografia RANSAC inliers:", int(mask.sum()), "/", len(src))
    def ap(H, x, y):
        d = H[2, 0]*x+H[2, 1]*y+H[2, 2]
        return ((H[0, 0]*x+H[0, 1]*y+H[0, 2])/d, (H[1, 0]*x+H[1, 1]*y+H[1, 2])/d)
    cap = cv2.VideoCapture(VIDEO); ok, frame = cap.read(); cap.release()
    for i, n in enumerate(NAMES):
        x, y = P[i]
        u, v = ap(Hm, x, y)
        near = min(np.linalg.norm(Q-np.array([u, v]), axis=1))
        cv2.circle(frame, (int(u), int(v)), 12, (0, 255, 255), 3)
        cv2.putText(frame, n.split()[-1][:6], (int(u)+14, int(v)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        print(f"  {n:20s} pred=({u:6.0f},{v:6.0f})  dist_det={near:5.0f}")
    for d in det[f]["persons"]:
        u, v = (d[0]+d[2])/2, d[3]
        cv2.circle(frame, (int(u), int(v)), 8, (0, 255, 0), 2)
    cv2.imwrite(os.path.join(HERE, "output", "bootstrap0.png"), frame)
    np.save(os.path.join(HERE, "calibration", "H_frame0.npy"), Hm)
    print("saved bootstrap0.png")


if __name__ == "__main__":
    main()
