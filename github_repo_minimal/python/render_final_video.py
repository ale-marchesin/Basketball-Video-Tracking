#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render finale v5:
 - anello ellittico ai piedi (bordo nero=Trentino, rosso=Milano), effetto vetro + numero di maglia
 - nome sotto l'anello
 - possesso palla (pallone vicino al CORPO + margine) -> anello luminoso + "X.X m dal canestro"
 - intro/outro con i loghi delle due squadre
"""
import cv2, json, os, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
AP = os.path.join(HERE, "video", "Sequenza 01_1.mp4")
EXCLUDE = {1, 11, 83, 84, 23, 51, 58, 94, 113, 106, 17, 40, 104, 120, 21, 62}
ASSIGN = {6: "ELLIS", 7: "TONUT", 3: "LAMB", 4: "CALE", 50: "CALE", 0: "NIANG",
          10: "MAWUGBE", 85: "LAMB", 5: "MANNION", 128: "MANNION",
          70: "SHIELDS", 2: "LEDAY", 129: "LEDAY", 8: "RICCI", 77: "RICCI"}
TEAM = {"ELLIS": "T", "TONUT": "M", "LAMB": "T", "CALE": "T", "NIANG": "T",
        "MAWUGBE": "T", "MANNION": "M", "SHIELDS": "M", "LEDAY": "M", "RICCI": "M"}
NUMBER = {"ELLIS": "1", "CALE": "3", "NIANG": "7", "LAMB": "22", "MAWUGBE": "21",
          "TONUT": "7", "MANNION": "2", "SHIELDS": "31", "LEDAY": "16", "RICCI": "17"}
STYLE = {"T": ((55, 55, 55), (10, 10, 10)), "M": ((35, 35, 205), (0, 0, 235))}
GLASS_A = 0.30
LAMB_CUT, SHIELDS_CUT = 178, 360
SHOW_FROM, SHOW_TO = 240, 392
INTRO_F, OUTRO_F = 130, 160
ELLIS_3P = "35.3%"
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def load_series():
    tracks = {t["id"]: t for t in json.load(open(os.path.join(HERE, "data", "tracks.json"))) if t["id"] not in EXCLUDE}
    raw = {}
    for tid, t in tracks.items():
        nm = ASSIGN.get(tid)
        for p in t["pts"]:
            f = int(p[0]); name = nm
            if tid == 3 and f >= LAMB_CUT: name = "MANNION"
            if tid == 70 and f >= SHIELDS_CUT: name = None
            if name is None: continue
            raw.setdefault(name, {})[f] = [p[1], p[2], p[5]-p[3], p[6]-p[4]]   # u,v,larghezza,altezza
    return raw


def smooth_fill(series, N, sw=9, maxgap=16):
    if not series: return {}
    fs = sorted(series)
    arr = np.array([series[f] for f in fs], float)
    def ma(a, k):
        out = a.copy(); h = k//2
        for i in range(len(a)):
            out[i] = a[max(0, i-h):i+h+1].mean(0)
        return out
    arr = ma(ma(arr, sw), sw)
    d = {f: arr[i] for i, f in enumerate(fs)}
    out = {f: d[f] for f in fs}
    for i in range(1, len(fs)):
        a, b = fs[i-1], fs[i]
        if 1 < b-a <= maxgap:
            va, vb = d[a], d[b]
            for f in range(a+1, b):
                t = (f-a)/(b-a); out[f] = va*(1-t)+vb*t
    return out


def paste_logo(base, logo_path, cx, cy, h):
    """incolla il logo centrato in (cx,cy) su un badge bianco arrotondato."""
    lg = Image.open(logo_path).convert("RGBA")
    w = int(lg.width * h / lg.height)
    lg = lg.resize((w, h), Image.LANCZOS)
    pad = 20
    bw, bh = w + 2*pad, h + 2*pad
    badge = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    bd = ImageDraw.Draw(badge)
    bd.rounded_rectangle([0, 0, bw-1, bh-1], radius=22, fill=(255, 255, 255, 255))
    badge.alpha_composite(lg, (pad, pad))
    base.alpha_composite(badge, (cx - bw//2, cy - bh//2))
    return bw


def build_cards():
    INTRO = Image.new("RGBA", (1834, 1028), (10, 12, 18, 255))
    d = ImageDraw.Draw(INTRO)
    txt = "FRECCIAROSSA FINAL EIGHT 2025"
    f = ImageFont.truetype(FB, 68)
    tw = d.textlength(txt, font=f); d.text(((1834-tw)/2, 150), txt, font=f, fill=(255, 255, 255))
    d.rectangle([(1834-260)/2, 250, (1834+260)/2, 256], fill=(60, 150, 255))
    paste_logo(INTRO, os.path.join(HERE, "logo_trento.png"), 610, 470, 210)
    paste_logo(INTRO, os.path.join(HERE, "logo_milano.png"), 1834-610, 470, 210)
    fv = ImageFont.truetype(FB, 60)
    d.text((880, 420), "VS", font=fv, fill=(150, 200, 255))
    fn = ImageFont.truetype(FB, 30)
    t1 = "DOLOMITI ENERGIA TRENTINO"; t2 = "EA7 EMPORIO ARMANI MILANO"
    d.text((470+120-d.textlength(t1, font=fn)/2, 600), t1, font=fn, fill=(255, 255, 255))
    d.text((1834-470-120-d.textlength(t2, font=fn)/2, 600), t2, font=fn, fill=(255, 255, 255))
    fs = ImageFont.truetype(FB, 38)
    s = "LA FINALE  ·  INALPI ARENA, TORINO"
    d.text(((1834-d.textlength(s, font=fs))/2, 760), s, font=fs, fill=(150, 200, 255))
    INTRO = np.array(INTRO.convert("RGB"))[:, :, ::-1].copy()   # RGB->BGR

    OUTRO = Image.new("RGBA", (1834, 1028), (10, 12, 18, 255))
    d = ImageDraw.Draw(OUTRO)
    f0 = ImageFont.truetype(FB, 52); s0 = "COPPA ITALIA 2025"
    d.text(((1834-d.textlength(s0, font=f0))/2, 130), s0, font=f0, fill=(200, 210, 225))
    f1 = ImageFont.truetype(FB, 82); s1 = "TRENTINO  79  –  63  MILANO"
    d.text(((1834-d.textlength(s1, font=f1))/2, 220), s1, font=f1, fill=(255, 255, 255))
    paste_logo(OUTRO, os.path.join(HERE, "logo_trento.png"), 610, 510, 210)
    paste_logo(OUTRO, os.path.join(HERE, "logo_milano.png"), 1834-610, 510, 210)
    f2 = ImageFont.truetype(FB, 46); s2 = "DOLOMITI ENERGIA TRENTINO CAMPIONE"
    d.text(((1834-d.textlength(s2, font=f2))/2, 700), s2, font=f2, fill=(120, 235, 200))
    d.rectangle([(1834-400)/2, 800, (1834+400)/2, 806], fill=(235, 60, 60))
    OUTRO = np.array(OUTRO.convert("RGB"))[:, :, ::-1].copy()   # RGB->BGR
    return INTRO, OUTRO


def main():
    N = 404
    raw = load_series()
    sm = {nm: smooth_fill(raw[nm], N) for nm in raw}

    H = np.load(os.path.join(HERE, "H_court.npy")); Hi = np.linalg.inv(H)
    M = np.load(os.path.join(HERE, "data", "camera_motion.npz"))["M"]

    def court_m(u, v, f):
        q = cv2.perspectiveTransform(np.array([[[u, v]]], np.float32), M[min(f, len(M)-1)]).reshape(2)
        d = Hi[2, 0]*q[0]+Hi[2, 1]*q[1]+Hi[2, 2]
        return ((Hi[0, 0]*q[0]+Hi[0, 1]*q[1]+Hi[0, 2])/d, (Hi[1, 0]*q[0]+Hi[1, 1]*q[1]+Hi[1, 2])/d)

    # possesso palla dal CSV (affidabile: palla e giocatori nello stesso sistema)
    poss = json.load(open(os.path.join(HERE, "data", "possession.json")))
    handler = [poss[f] if f < len(poss) else None for f in range(N)]

    cap = cv2.VideoCapture(AP); frames = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        frames.append(fr)
    cap.release()
    N = min(404, len(frames))

    # pannello Ellis
    PANEL = Image.new("RGBA", (660, 250), (0, 0, 0, 0)); pd = ImageDraw.Draw(PANEL)
    pd.rounded_rectangle([0, 0, 659, 249], radius=18, fill=(14, 16, 24, 225), outline=(255, 255, 255, 90), width=2)
    pd.rectangle([0, 0, 8, 249], fill=(60, 150, 255, 255))
    pd.text((34, 22), "QUINN ELLIS  ·  #1", font=ImageFont.truetype(FB, 44), fill=(255, 255, 255, 255))
    pd.text((34, 80), "PERCENTUALI STAGIONE 2024/25", font=ImageFont.truetype(FB, 24), fill=(175, 185, 205, 255))
    pd.text((34, 122), "TIRI DA 3 PUNTI", font=ImageFont.truetype(FB, 30), fill=(255, 205, 80, 255))
    pd.text((330, 104), ELLIS_3P, font=ImageFont.truetype(FB, 74), fill=(90, 235, 130, 255))

    INTRO, OUTRO = build_cards()

    out = os.path.join(HERE, "video_finale.mp4")
    dly = int(INTRO_F/60*1000)
    fo = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                           "-s", "1834x1028", "-r", "60", "-i", "-", "-i", AP,
                           "-filter_complex", f"[1:a]adelay={dly}|{dly},apad[a]",
                           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)

    def fade(img, a):
        return cv2.addWeighted(img, a, np.zeros_like(img), 1-a, 0)

    for f in range(INTRO_F):
        t = f/INTRO_F; a = max(0.0, min(1.0, t/0.22, (1-t)/0.22))
        fo.stdin.write(fade(INTRO, a).tobytes())

    for f in range(N):
        img = frames[f].copy()
        present = [(nm,)+tuple(sm[nm][f]) for nm in TEAM if f in sm[nm]]
        kept = []
        for rec in sorted(present, key=lambda z: -z[3]):
            if all(math.hypot(rec[1]-k[1], rec[2]-k[2]) > 65 for k in kept): kept.append(rec)
        for (nm, u, v, w, h) in kept:
            fill, border = STYLE[TEAM[nm]]
            rx = max(24, min(74, 0.60*w)); ry = 0.36*rx
            c = (int(u), int(v))
            ov = img.copy(); cv2.ellipse(ov, c, (int(rx), int(ry)), 0, 0, 360, fill, -1)
            cv2.addWeighted(ov, GLASS_A, img, 1-GLASS_A, 0, img)
            ov2 = img.copy(); cv2.ellipse(ov2, (c[0], c[1]-int(ry*0.30)), (int(rx*0.72), int(ry*0.55)), 0, 0, 360, (255, 255, 255), -1)
            cv2.addWeighted(ov2, 0.10, img, 0.90, 0, img)
            if nm == handler[f]:
                cv2.ellipse(img, c, (int(rx)+5, int(ry)+5), 0, 0, 360, (60, 220, 255), 3)
            if nm == "ELLIS" and SHOW_FROM <= f <= SHOW_TO:
                cv2.ellipse(img, c, (int(rx)+7, int(ry)+7), 0, 0, 360, (90, 235, 130), 3)
            cv2.ellipse(img, c, (int(rx), int(ry)), 0, 0, 360, border, 2)
            num = NUMBER[nm]; fs = max(0.42, min(0.8, rx/60.0))
            (tw, th), _ = cv2.getTextSize(num, cv2.FONT_HERSHEY_SIMPLEX, fs, 2)
            cv2.putText(img, num, (c[0]-tw//2, c[1]+th//2), cv2.FONT_HERSHEY_SIMPLEX, fs, (255, 255, 255), 2)
            cv2.putText(img, num, (c[0]-tw//2, c[1]+th//2), cv2.FONT_HERSHEY_SIMPLEX, fs, (30, 30, 30), 1)
            (tw2, th2), _ = cv2.getTextSize(nm, cv2.FONT_HERSHEY_SIMPLEX, 0.60, 2)
            org = (c[0]-tw2//2, c[1]+int(ry)+th2+8)
            cv2.rectangle(img, (org[0]-5, org[1]-th2-4), (org[0]+tw2+5, org[1]+5), (12, 12, 12), -1)
            cv2.putText(img, nm, org, cv2.FONT_HERSHEY_SIMPLEX, 0.60, (255, 255, 255), 2)
            if nm == handler[f]:
                cx, cy = court_m(u, v, f); dist = math.hypot(cx-12.425, cy)
                lab = f"{dist:.1f} m dal canestro"
                (tw3, th3), _ = cv2.getTextSize(lab, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
                o3 = (c[0]-tw3//2, c[1]-int(ry)-12)
                cv2.rectangle(img, (o3[0]-6, o3[1]-th3-6), (o3[0]+tw3+6, o3[1]+6), (20, 20, 30), -1)
                cv2.rectangle(img, (o3[0]-6, o3[1]-th3-6), (o3[0]+tw3+6, o3[1]+6), (60, 220, 255), 1)
                cv2.putText(img, lab, o3, cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        if SHOW_FROM <= f <= SHOW_TO:
            ramp = 12; a = 1.0
            if f < SHOW_FROM+ramp: a = (f-SHOW_FROM)/ramp
            elif f > SHOW_TO-ramp: a = (SHOW_TO-f)/ramp
            if a > 0.01:
                pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).convert("RGBA")
                pan = PANEL.copy()
                if a < 0.999:
                    al = pan.split()[3].point(lambda p: int(p*max(0, min(1, a)))); pan.putalpha(al)
                pil.alpha_composite(pan, (28, 28))
                img = cv2.cvtColor(np.array(pil.convert("RGB")), cv2.COLOR_RGB2BGR)
        fo.stdin.write(img.tobytes())
        if f % 80 == 0: print("main", f, flush=True)

    for f in range(OUTRO_F):
        t = f/OUTRO_F; a = max(0.0, min(1.0, t/0.18, (1-t)/0.22))
        fo.stdin.write(fade(OUTRO, a).tobytes())
    fo.stdin.close(); fo.wait()
    print("fatto ->", out)


if __name__ == "__main__":
    main()
