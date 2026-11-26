import json
import math
import subprocess
import os

# Minimal 5x7 bitmap font for rendering crisp scoreboard text, numbers & player names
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
    ':': ["00000","00100","00100","00000","00100","00100","00000"],
    '.': ["00000","00000","00000","00000","00000","00110","00110"],
    '-': ["00000","00000","00000","11111","00000","00000","00000"],
    '/': ["00001","00010","00100","01000","10000","00000","00000"],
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

def draw_box(buf, x1, y1, x2, y2, color, WIDTH, HEIGHT):
    for py in range(y1, y2):
        if 0 <= py < HEIGHT:
            for px in range(x1, x2):
                if 0 <= px < WIDTH:
                    idx = (py * WIDTH + px) * 3
                    buf[idx] = color[0]
                    buf[idx+1] = color[1]
                    buf[idx+2] = color[2]

def draw_filled_circle(buf, cx, cy, r, color, WIDTH, HEIGHT):
    for dy in range(-r, r + 1):
        py = cy + dy
        if 0 <= py < HEIGHT:
            for dx in range(-r, r + 1):
                px = cx + dx
                if 0 <= px < WIDTH:
                    if dx*dx + dy*dy <= r*r:
                        idx = (py * WIDTH + px) * 3
                        buf[idx] = color[0]
                        buf[idx+1] = color[1]
                        buf[idx+2] = color[2]

def draw_circle_outline(buf, cx, cy, r, thickness, color, WIDTH, HEIGHT):
    r_inner_sq = max(0, r - thickness) ** 2
    r_outer_sq = r ** 2
    for dy in range(-r, r + 1):
        py = cy + dy
        if 0 <= py < HEIGHT:
            for dx in range(-r, r + 1):
                px = cx + dx
                if 0 <= px < WIDTH:
                    d2 = dx*dx + dy*dy
                    if r_inner_sq <= d2 <= r_outer_sq:
                        idx = (py * WIDTH + px) * 3
                        buf[idx] = color[0]
                        buf[idx+1] = color[1]
                        buf[idx+2] = color[2]

def draw_line(buf, x0, y0, x1, y1, color, WIDTH, HEIGHT):
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    while True:
        if 0 <= x0 < WIDTH and 0 <= y0 < HEIGHT:
            idx = (y0 * WIDTH + x0) * 3
            buf[idx] = color[0]
            buf[idx+1] = color[1]
            buf[idx+2] = color[2]
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy

def build_mp4_video():
    with open("tracking_data.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    times = data["times"]
    total_frames = data["total_frames"]
    players = data["players"]
    ball = data["ball"]

    WIDTH, HEIGHT = 1280, 720
    FPS = 60
    output_mp4 = "tracking_video_trentino_milano.mp4"

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",
        "-crf", "18",
        output_mp4
    ]

    process = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def map_coords(x, y):
        cx = WIDTH / 2
        cy = HEIGHT / 2 + 10
        scale = 0.55
        return int(cx + x * scale), int(cy + y * scale)

    # Colors
    BG_COLOR = (11, 14, 20)
    COURT_BG = (18, 24, 38)
    LINE_COLOR = (70, 90, 120)
    SCORE_BG = (15, 23, 42)
    TRENTINO_COLOR = (235, 55, 65)
    TRENTINO_BORDER = (255, 255, 255)
    MILANO_COLOR = (30, 140, 240)
    MILANO_BORDER = (255, 255, 255)
    BALL_COLOR = (255, 140, 0)
    WHITE = (255, 255, 255)
    TEXT_DIM = (160, 180, 200)
    GOLD = (245, 158, 11)

    # Pre-render background court
    base_buf = bytearray(WIDTH * HEIGHT * 3)
    for i in range(0, len(base_buf), 3):
        base_buf[i] = BG_COLOR[0]
        base_buf[i+1] = BG_COLOR[1]
        base_buf[i+2] = BG_COLOR[2]

    # Draw court area
    c_x1, c_y1 = map_coords(-800, -380)
    c_x2, c_y2 = map_coords(750, 400)
    draw_box(base_buf, c_x1, c_y1, c_x2, c_y2, COURT_BG, WIDTH, HEIGHT)

    # Court markings
    draw_line(base_buf, c_x1, c_y1, c_x2, c_y1, LINE_COLOR, WIDTH, HEIGHT)
    draw_line(base_buf, c_x2, c_y1, c_x2, c_y2, LINE_COLOR, WIDTH, HEIGHT)
    draw_line(base_buf, c_x2, c_y2, c_x1, c_y2, LINE_COLOR, WIDTH, HEIGHT)
    draw_line(base_buf, c_x1, c_y2, c_x1, c_y1, LINE_COLOR, WIDTH, HEIGHT)

    c_mid_x, _ = map_coords(0, 0)
    draw_line(base_buf, c_mid_x, c_y1, c_mid_x, c_y2, LINE_COLOR, WIDTH, HEIGHT)
    mid_cx, mid_cy = map_coords(0, 0)
    draw_circle_outline(base_buf, mid_cx, mid_cy, 60, 2, LINE_COLOR, WIDTH, HEIGHT)

    left_key_cx, left_key_cy = map_coords(-700, 0)
    right_key_cx, right_key_cy = map_coords(650, 0)
    draw_circle_outline(base_buf, left_key_cx, left_key_cy, 130, 2, LINE_COLOR, WIDTH, HEIGHT)
    draw_circle_outline(base_buf, right_key_cx, right_key_cy, 130, 2, LINE_COLOR, WIDTH, HEIGHT)

    # Render Frames
    for f in range(total_frames):
        buf = bytearray(base_buf)

        # Draw Top Scoreboard Header Bar
        draw_box(buf, 200, 20, 1080, 75, SCORE_BG, WIDTH, HEIGHT)
        draw_line(buf, 200, 75, 1080, 75, LINE_COLOR, WIDTH, HEIGHT)
        draw_text(buf, "TRENTINO", 230, 38, 3, TRENTINO_COLOR, WIDTH, HEIGHT)
        draw_text(buf, "VS", 625, 42, 2, TEXT_DIM, WIDTH, HEIGHT)
        draw_text(buf, "MILANO", 910, 38, 3, MILANO_COLOR, WIDTH, HEIGHT)

        t_sec = times[f]
        clock_str = f"00:0{int(t_sec)}.{int((t_sec % 1) * 10)}"
        draw_text(buf, clock_str, 595, 26, 2, GOLD, WIDTH, HEIGHT)

        # Draw Ball Trail
        start_trail = max(0, f - 15)
        for tf in range(start_trail, f):
            bx, by = map_coords(ball["x"][tf], ball["y"][tf])
            alpha = (tf - start_trail) / 15.0
            r_trail = int(2 + alpha * 4)
            draw_filled_circle(buf, bx, by, r_trail, (int(255 * alpha), int(140 * alpha), 0), WIDTH, HEIGHT)

        # Draw Ball
        cur_bx, cur_by = map_coords(ball["x"][f], ball["y"][f])
        draw_filled_circle(buf, cur_bx, cur_by, 9, BALL_COLOR, WIDTH, HEIGHT)
        draw_circle_outline(buf, cur_bx, cur_by, 11, 2, WHITE, WIDTH, HEIGHT)

        # Draw Players
        for p_name, p_info in players.items():
            px, py = map_coords(p_info["x"][f], p_info["y"][f])
            team = p_info["team"]

            color = TRENTINO_COLOR if team == "Trentino" else MILANO_COLOR
            border = TRENTINO_BORDER if team == "Trentino" else MILANO_BORDER

            draw_filled_circle(buf, px, py, 10, color, WIDTH, HEIGHT)
            draw_circle_outline(buf, px, py, 12, 2, border, WIDTH, HEIGHT)

            # Draw Player Jersey Number and Last Name Label
            last_name = p_name.split()[-1].upper()[:6]
            label_str = f"{p_info['number']}.{last_name}"
            draw_text(buf, label_str, px - 20, py - 24, 1, WHITE, WIDTH, HEIGHT)

        # Draw Bottom Timeline Scrubber
        draw_box(buf, 100, 670, 1180, 700, SCORE_BG, WIDTH, HEIGHT)
        draw_line(buf, 100, 670, 1180, 670, LINE_COLOR, WIDTH, HEIGHT)

        pct = f / (total_frames - 1)
        scrub_x = int(100 + pct * 1080)
        draw_line(buf, 100, 685, 1180, 685, LINE_COLOR, WIDTH, HEIGHT)
        draw_line(buf, 100, 685, scrub_x, 685, GOLD, WIDTH, HEIGHT)
        draw_filled_circle(buf, scrub_x, 685, 6, WHITE, WIDTH, HEIGHT)

        process.stdin.write(buf)

        if f % 100 == 0 or f == total_frames - 1:
            print(f"Frame {f}/{total_frames} ({f/total_frames*100:.1f}%)")

    process.stdin.close()
    process.wait()
    print(f"Video rendering finished: {output_mp4}")

if __name__ == "__main__":
    build_mp4_video()
