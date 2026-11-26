#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Step 1: rileva le persone (e la palla) in ogni frame con YOLO."""
import cv2, json, os, sys, time
from ultralytics import YOLO

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
VIDEO = os.path.join(HERE, "video", "Sequenza 01_1.mp4")
OUT = os.path.join(HERE, "data", "detections.json")
NFRAMES = 488

def main():
    cap = cv2.VideoCapture(VIDEO)
    model = YOLO("yolo11n.pt")
    frames = []
    i = 0
    t0 = time.time()
    while i < NFRAMES:
        ok, frame = cap.read()
        if not ok: break
        r = model.predict(frame, imgsz=1024, conf=0.25, classes=[0, 32],
                          verbose=False, device="cpu")[0]
        persons, balls = [], []
        for b in r.boxes:
            cls = int(b.cls[0]); x1, y1, x2, y2 = [float(v) for v in b.xyxy[0]]
            cf = float(b.conf[0])
            if cls == 0:
                persons.append([round(x1,1), round(y1,1), round(x2,1), round(y2,1), round(cf,3)])
            elif cls == 32:
                balls.append([round(x1,1), round(y1,1), round(x2,1), round(y2,1), round(cf,3)])
        frames.append({"i": i, "persons": persons, "balls": balls})
        i += 1
        if i % 40 == 0:
            el = time.time()-t0
            print(f"  frame {i}/{NFRAMES}  ({el:.0f}s, {el/i:.2f}s/frame)", flush=True)
    cap.release()
    json.dump({"fps": 60, "n": len(frames), "frames": frames}, open(OUT, "w"))
    print("scritto", OUT, "frame:", len(frames))

if __name__ == "__main__":
    main()
