import json
import math
import subprocess
import os

FONT_5X7 = {
    '0': ["01110","10001","10011","10101","11001","10001","01110"],
    '1': ["00100","01100","00100","00100","00100","00100","01110"],
    '2': ["01110","10001","00001","00010","00100","01000","11111"],
    '3': ["11111","00010","00100","00010","00001","10001","01110"],
    '4': ["00010","00110","01010","10010","11111","00010","00010"],
    '5': ["11111","10000","11110","00001","00001","10001","01110"],
    '6': ["00110","01000","10000","11110","10001","10001","01110"],
    '7': ["11111","00001","00010","00100","01000","01000","01000"],
    '8': ["01110","10001","10001","01110","10001","10001","01110"],
    '9': ["01110","10001","10001","01111","00001","00010","01100"],
    'A': ["01110","10001","10001","11111","10001","10001","10001"],
    'B': ["11110","10001","10001","11110","10001","10001","11110"],
    'C': ["01111","10000","10000","10000","10000","10000","01111"],
    'D': ["11110","10001","10001","10001","10001","10001","11110"],
    'E': ["11111","10000","10000","11110","10000","10000","11111"],
    'F': ["11111","10000","10000","11110","10000","10000","10000"],
    'G': ["01111","10000","10000","10011","10001","10001","01110"],
    'H': ["10001","10001","10001","11111","10001","10001","10001"],
    'I': ["01110","00100","00100","00100","00100","00100","01110"],
    'J': ["00001","00001","00001","00001","10001","10001","01110"],
    'K': ["10001","10010","10100","11000","10100","10010","10001"],
    'L': ["10000","10000","10000","10000","10000","10000","11111"],
    'M': ["10001","11011","10101","10001","10001","10001","10001"],
    'N': ["10001","11001","10101","10011","10001","10001","10001"],
    'O': ["01110","10001","10001","10001","10001","10001","01110"],
    'P': ["11110","10001","10001","11110","10000","10000","10000"],
    'Q': ["01110","10001","10001","10001","10101","10010","01101"],
    'R': ["11110","10001","10001","11110","10100","10010","10001"],
    'S': ["01111","10000","10000","01110","00001","00001","11110"],
    'T': ["11111","00100","00100","00100","00100","00100","00100"],
    'U': ["10001","10001","10001","10001","10001","10001","01110"],
    'V': ["10001","10001","10001","10001","10001","01010","00100"],
    'W': ["10001","10001","10001","10101","10101","11011","10001"],
    'X': ["10001","10001","01010","00100","01010","10001","10001"],
    'Y': ["10001","10001","01010","00100","00100","00100","00100"],
    'Z': ["11111","00001","00010","00100","01000","10000","11111"],
    ' ': ["00000","00000","00000","00000","00000","00000","00000"],
    '.': ["00000","00000","00000","00000","00000","00110","00110"],
}

def draw_text(buf, text, start_x, start_y, scale, color, WIDTH, HEIGHT):
    text = text.upper()
    cur_x = start_x
    for char in text:
        glyph = FONT_5X7.get(char, FONT_5X7[' '])
        for row_idx, row in enumerate(glyph):
            for col_idx, bit in enumerate(row):
                if bit == '1':
                    for sy in range(scale):
                        py = start_y + row_idx * scale + sy
                        if 0 <= py < HEIGHT:
                            for sx in range(scale):
                                px = cur_x + col_idx * scale + sx
                                if 0 <= px < WIDTH:
                                    idx = (py * WIDTH + px) * 3
                                    buf[idx] = color[0]
                                    buf[idx+1] = color[1]
                                    buf[idx+2] = color[2]
        cur_x += (5 + 1) * scale

def draw_filled_ellipse(buf, cx, cy, rx, ry, color, WIDTH, HEIGHT):
    for dy in range(-ry, ry + 1):
        py = cy + dy
        if 0 <= py < HEIGHT:
            for dx in range(-rx, rx + 1):
                px = cx + dx
                if 0 <= px < WIDTH:
                    if (dx*dx)/(rx*rx + 1e-5) + (dy*dy)/(ry*ry + 1e-5) <= 1.0:
                        idx = (py * WIDTH + px) * 3
                        buf[idx] = int(buf[idx] * 0.25 + color[0] * 0.75)
                        buf[idx+1] = int(buf[idx+1] * 0.25 + color[1] * 0.75)
                        buf[idx+2] = int(buf[idx+2] * 0.25 + color[2] * 0.75)

def draw_ellipse_outline(buf, cx, cy, rx, ry, thickness, color, WIDTH, HEIGHT):
    rx_in, ry_in = max(1, rx - thickness), max(1, ry - thickness)
    for dy in range(-ry, ry + 1):
        py = cy + dy
        if 0 <= py < HEIGHT:
            for dx in range(-rx, rx + 1):
                px = cx + dx
                if 0 <= px < WIDTH:
                    val_out = (dx*dx)/(rx*rx) + (dy*dy)/(ry*ry)
                    val_in = (dx*dx)/(rx_in*rx_in) + (dy*dy)/(ry_in*ry_in)
                    if val_in >= 1.0 and val_out <= 1.0:
                        idx = (py * WIDTH + px) * 3
                        buf[idx] = color[0]
                        buf[idx+1] = color[1]
                        buf[idx+2] = color[2]

def draw_label_badge(buf, text, cx, cy, bg_color, text_color, WIDTH, HEIGHT):
    scale = 2
    pad_x, pad_y = 8, 5
    text_w = len(text) * 6 * scale
    text_h = 7 * scale

    box_w = text_w + pad_x * 2
    box_h = text_h + pad_y * 2
    bx1 = cx - box_w // 2
    by1 = cy - box_h - 18
    bx2 = bx1 + box_w
    by2 = by1 + box_h

    # Pointer line to feet
    for py in range(by2, cy):
        if 0 <= py < HEIGHT and 0 <= cx < WIDTH:
            idx = (py * WIDTH + cx) * 3
            buf[idx] = 255
            buf[idx+1] = 255
            buf[idx+2] = 255

    # Dark badge box
    for py in range(by1, by2):
        if 0 <= py < HEIGHT:
            for px in range(bx1, bx2):
                if 0 <= px < WIDTH:
                    idx = (py * WIDTH + px) * 3
                    buf[idx] = int(buf[idx] * 0.15 + bg_color[0] * 0.85)
                    buf[idx+1] = int(buf[idx+1] * 0.15 + bg_color[1] * 0.85)
                    buf[idx+2] = int(buf[idx+2] * 0.15 + bg_color[2] * 0.85)

    # White border
    for px in range(bx1, bx2):
        if 0 <= px < WIDTH:
            if 0 <= by1 < HEIGHT:
                idx = (by1 * WIDTH + px) * 3
                buf[idx], buf[idx+1], buf[idx+2] = 255, 255, 255
            if 0 <= by2 - 1 < HEIGHT:
                idx = ((by2 - 1) * WIDTH + px) * 3
                buf[idx], buf[idx+1], buf[idx+2] = 255, 255, 255
    for py in range(by1, by2):
        if 0 <= py < HEIGHT:
            if 0 <= bx1 < WIDTH:
                idx = (py * WIDTH + bx1) * 3
                buf[idx], buf[idx+1], buf[idx+2] = 255, 255, 255
            if 0 <= bx2 - 1 < WIDTH:
                idx = (py * WIDTH + (bx2 - 1)) * 3
                buf[idx], buf[idx+1], buf[idx+2] = 255, 255, 255

    draw_text(buf, text, bx1 + pad_x, by1 + pad_y, scale, text_color, WIDTH, HEIGHT)

def process_video_overlay():
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    input_video = os.path.join(ROOT, "video", "Sequenza 01_1.mp4")
    if not os.path.exists(input_video):
        input_video = os.path.join(ROOT, "Sequenza 01_1.mp4")
    output_video = os.path.join(ROOT, "output", "Sequenza_01_1_TRACKING_OVERLAY.mp4")

    with open(os.path.join(ROOT, "data", "perfect_feet_trajectories.json"), "r", encoding="utf-8") as f:
        tracking = json.load(f)

    WIDTH, HEIGHT = 1834, 1028
    FPS = 60
    frame_bytes = WIDTH * HEIGHT * 3

    read_cmd = [
        "ffmpeg", "-i", input_video,
        "-f", "image2pipe",
        "-pix_fmt", "rgb24",
        "-vcodec", "rawvideo", "-"
    ]
    reader_proc = subprocess.Popen(read_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    write_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-i", input_video,
        "-map", "0:v:0",
        "-map", "1:a:0?",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",
        "-crf", "18",
        "-c:a", "copy",
        output_video
    ]
    writer_proc = subprocess.Popen(write_cmd, stdin=subprocess.PIPE)

    players = tracking["players"]
    ball = tracking["ball"]
    total_frames = tracking["total_frames"]

    TRENTINO_BG = (220, 38, 38)
    MILANO_BG = (2, 132, 199)
    BALL_COLOR = (255, 140, 0)

    print(f"Rendering 100% LOCKED player feet tracking overlay onto {input_video} ({total_frames} frames)...")

    frame_idx = 0
    while True:
        raw_frame = reader_proc.stdout.read(frame_bytes)
        if not raw_frame or len(raw_frame) < frame_bytes:
            break

        buf = bytearray(raw_frame)
        f = min(frame_idx, total_frames - 1)

        # Draw Ball Trail
        start_trail = max(0, f - 15)
        for tf in range(start_trail, f):
            bx = int(ball["u"][tf])
            by = int(ball["v"][tf])
            alpha = (tf - start_trail) / 15.0
            r_trail = int(3 + alpha * 5)
            draw_filled_ellipse(buf, bx, by, r_trail, int(r_trail * 0.6), BALL_COLOR, WIDTH, HEIGHT)

        # Draw Ball Marker
        cur_bx = int(ball["u"][f])
        cur_by = int(ball["v"][f])
        draw_filled_ellipse(buf, cur_bx, cur_by, 12, 7, BALL_COLOR, WIDTH, HEIGHT)
        draw_ellipse_outline(buf, cur_bx, cur_by, 14, 8, 2, (255, 255, 255), WIDTH, HEIGHT)

        # Draw Player Floor Rings & Floating Name Badges
        for p_name, p_info in players.items():
            px = int(p_info["u"][f])
            py = int(p_info["v"][f])
            team = p_info["team"]

            bg_color = TRENTINO_BG if team == "Trentino" else MILANO_BG

            # Glowing Floor Ring Ellipse directly under feet
            draw_filled_ellipse(buf, px, py, 28, 14, bg_color, WIDTH, HEIGHT)
            draw_ellipse_outline(buf, px, py, 30, 16, 2, (255, 255, 255), WIDTH, HEIGHT)

            # Floating Player Tag Label
            last_name = p_name.split()[-1].upper()
            tag_text = f"{p_info['number']}. {last_name}"
            draw_label_badge(buf, tag_text, px, py - 12, bg_color, (255, 255, 255), WIDTH, HEIGHT)

        writer_proc.stdin.write(buf)
        frame_idx += 1

        if frame_idx % 100 == 0:
            print(f"Overlay progress: frame {frame_idx}/{total_frames} ({frame_idx/total_frames*100:.1f}%)")

    writer_proc.stdin.close()
    writer_proc.wait()
    reader_proc.wait()

    print(f"Finished rendering 100% locked tracking video: {output_video}")

if __name__ == "__main__":
    process_video_overlay()
