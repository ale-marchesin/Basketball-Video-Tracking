#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stabilizza il video: stima la panoramica della camera frame per frame (ORB)
e salva M_f = trasformazione che porta il frame f nello spazio del frame 0."""
import cv2, json, os
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
VIDEO = os.path.join(HERE, "video", "Sequenza 01_1.mp4")
N = 488


def main():
    cap = cv2.VideoCapture(VIDEO)
    frames = []
    for i in range(N):
        ok, f = cap.read()
        if not ok: break
        frames.append(f)
    cap.release()
    orb = cv2.ORB_create(4000)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    gray = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
    kp = []; des = []
    for g in gray:
        k, d = orb.detectAndCompute(g, None)
        kp.append(k); des.append(d)
    M = [np.eye(3)]
    for f in range(1, N):
        if des[f] is None or des[f-1] is None:
            M.append(M[-1].copy()); continue
        matches = bf.match(des[f-1], des[f])
        matches = sorted(matches, key=lambda m: m.distance)[:800]
        if len(matches) < 12:
            M.append(M[-1].copy()); continue
        src = np.float32([kp[f-1][m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
        dst = np.float32([kp[f][m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
        H, mask = cv2.findHomography(dst, src, cv2.RANSAC, 3.0)  # frame f -> frame f-1
        if H is None:
            M.append(M[-1].copy()); continue
        M.append(M[-1] @ H)
        if f % 40 == 0:
            print(f"  frame {f}  inliers={int(mask.sum())}/{len(matches)}", flush=True)
    np.savez(os.path.join(HERE, "data", "camera_motion.npz"), M=np.array(M))
    print("salvato camera_motion.npz")


if __name__ == "__main__":
    main()
