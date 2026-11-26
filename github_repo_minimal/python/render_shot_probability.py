#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render: overlay sul video originale con
  - un cerchio sotto i piedi di ogni giocatore (colore squadra)
  - il riempimento del cerchio / etichetta = probabilita' di canestro xFG%
    (calcolata dal punto in cui la palla arriva, modello shot_model.py)
  - il giocatore che ha la palla viene evidenziato con nome + distanza + %

Uso:  python3 render_shot_percent.py [input.mp4] [output.mp4]
"""
import sys, json, math, os, subprocess
from PIL import Image, ImageDraw, ImageFont
import shot_model as SM

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
IN  = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "video", "Sequenza 01_1.mp4")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "shot_percent_overlay.mp4")
W, H, FPS = 1834, 1028, 60

# ── geometria (tunabile): canestro in coordinate CSV + scala metri/unit ──
BASKET_CSV = (800.0, 0.0)
SCALE      = 0.009            # metri per unita' di tracking
OWNER_MAX  = 260.0           # unita': oltre questa distanza palla-giocatore = "in volo"

# ── stile ──
COL = {"Trentino": (60, 150, 255), "Milano": (255, 200, 60)}
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
F_BIG  = ImageFont.truetype(FONT, 46)
F_MED  = ImageFont.truetype(FONT, 30)
F_SMALL= ImageFont.truetype(FONT, 24)


def pct_color(p):
    """verde (alto) -> giallo -> rosso (basso)."""
    p = max(0.15, min(0.60, p))
    t = (p - 0.15) / (0.60 - 0.15)
    if t < 0.5:
        k = t / 0.5
        return (int(230 + (235-230)*k), int(60 + (185-60)*k), int(55 + (45-55)*k))
    k = (t - 0.5) / 0.5
    return (int(235 + (55-235)*k), int(185 + (205-185)*k), int(45 + (110-45)*k))


def ring_image(radius, width, color, fill_frac=None, fill_color=None):
    d = radius * 2 + 6
    im = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    c = d // 2
    if fill_frac is not None:
        dr.ellipse([c-radius+width, c-radius+width, c+radius-width, c+radius-width],
                   fill=fill_color)
    dr.ellipse([c-radius, c-radius, c+radius, c+radius], outline=color + (235,), width=width)
    return im


def main():
    players = SM.load_players()
    track = json.load(open(os.path.join(HERE, "data", "tracking_data.json"), encoding="utf-8"))
    feet  = json.load(open(os.path.join(HERE, "data", "perfect_feet_trajectories.json"), encoding="utf-8"))
    N = track["total_frames"]
    Bx, By = BASKET_CSV

    def dist_m(cx, cy):
        return math.hypot(cx - Bx, cy - By) * SCALE

    ff_in = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", IN, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE)
    ff_out = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-i", IN, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "medium",
         "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", OUT],
        stdin=subprocess.PIPE)

    fbytes = W * H * 3
    idx = 0
    while True:
        raw = ff_in.stdout.read(fbytes)
        if not raw or len(raw) < fbytes:
            break
        f = min(idx, N - 1)
        frame = Image.frombytes("RGB", (W, H), raw)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)

        # palla e proprietario
        bx, by = track["ball"]["x"][f], track["ball"]["y"][f]
        owner, omin = None, 1e9
        for name in track["players"]:
            px, py = track["players"][name]["x"][f], track["players"][name]["y"][f]
            if px is None: continue
            dd = math.hypot(px - bx, py - by)
            if dd < omin: omin, owner = dd, name
        if omin > OWNER_MAX: owner = None

        # cerchi sotto ogni giocatore
        for name, p in track["players"].items():
            u = feet["players"][name]["u"][f]; v = feet["players"][name]["v"][f]
            cx, cy = p["x"][f], p["y"][f]
            if cx is None: continue
            d = dist_m(cx, cy)
            xp = SM.xfg(d, players[name]["p2"], players[name]["p3"])
            col = COL[p["team"]]
            is_owner = (name == owner)
            rad = 34 if is_owner else 26
            wid = 6 if is_owner else 4
            ring = ring_image(rad, wid, col, fill_frac=xp if is_owner else None,
                              fill_color=pct_color(xp) + (110,))
            ov.alpha_composite(ring, (int(u) - ring.width // 2, int(v) - ring.height // 2))
            # percentuale accanto al cerchio
            txt = f"{xp*100:.0f}%"
            fnt = F_MED if is_owner else F_SMALL
            fill = (255, 255, 255, 255) if is_owner else (235, 235, 235, 210)
            dr.text((u + rad + 6, v - 14), txt, font=fnt, fill=fill,
                    stroke_width=3, stroke_fill=(0, 0, 0, 200))

        # cartellino del giocatore con la palla
        if owner:
            u = feet["players"][owner]["u"][f]; v = feet["players"][owner]["v"][f]
            p = track["players"][owner]
            d = dist_m(p["x"][f], p["y"][f])
            xp = SM.xfg(d, players[owner]["p2"], players[owner]["p3"])
            label = f"{owner.split()[-1].upper()}  {xp*100:.0f}%   {d:.1f}m {SM.zone_label(d)}"
            tb = dr.textbbox((0, 0), label, font=F_MED)
            tw, th = tb[2]-tb[0], tb[3]-tb[1]
            x0, y0 = u - tw/2 - 16, v - 118
            dr.rounded_rectangle([x0, y0, x0+tw+32, y0+th+22], radius=10,
                                 fill=(10, 12, 18, 210), outline=COL[p["team"]] + (255,), width=3)
            dr.text((x0+16, y0+11), label, font=F_MED, fill=(255, 255, 255, 255))

        frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
        ff_out.stdin.write(frame.tobytes())
        idx += 1
        if idx % 60 == 0:
            print(f"  {idx} frame...", flush=True)

    ff_in.stdout.close(); ff_in.wait()
    ff_out.stdin.close(); ff_out.wait()
    print("Fatto ->", OUT)


if __name__ == "__main__":
    main()
