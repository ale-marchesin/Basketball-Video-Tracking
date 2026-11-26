import csv
import json
import math
import os

PLAYERS_INFO = {
    "Saliou Niang": {"team": "Trentino", "col_x": 9, "col_y": 10, "number": 1, "pos": "F"},
    "Quinn Ellis": {"team": "Trentino", "col_x": 21, "col_y": 22, "number": 3, "pos": "G"},
    "Selom Mawugbe": {"team": "Trentino", "col_x": 17, "col_y": 18, "number": 12, "pos": "C"},
    "Myles Cale": {"team": "Trentino", "col_x": 11, "col_y": 12, "number": 9, "pos": "G"},
    "Anthony Lamb": {"team": "Trentino", "col_x": 7, "col_y": 8, "number": 2, "pos": "F"},
    
    "Zach LeDay": {"team": "Milano", "col_x": 3, "col_y": 4, "number": 32, "pos": "F/C"},
    "Nico Mannion": {"team": "Milano", "col_x": 23, "col_y": 24, "number": 4, "pos": "PG"},
    "Leandro Bolmaro": {"team": "Milano", "col_x": 15, "col_y": 16, "number": 10, "pos": "G"},
    "Giampaolo Ricci": {"team": "Milano", "col_x": 13, "col_y": 14, "number": 17, "pos": "F"},
    "Stefano Tonut": {"team": "Milano", "col_x": 1, "col_y": 2, "number": 7, "pos": "SG"},
}

BALL_INFO = {"col_x": 5, "col_y": 6}

def clean_series(arr):
    # arr has float or None
    n = len(arr)
    # find valid indices
    valid_idxs = [i for i, v in enumerate(arr) if v is not None]
    if not valid_idxs:
        return [0.0] * n
    
    result = list(arr)
    # Fill leading Nones
    first_valid = valid_idxs[0]
    for i in range(first_valid):
        result[i] = arr[first_valid]
        
    # Fill trailing Nones
    last_valid = valid_idxs[-1]
    for i in range(last_valid + 1, n):
        result[i] = arr[last_valid]
        
    # Interpolate middle Nones
    for k in range(len(valid_idxs) - 1):
        idx1 = valid_idxs[k]
        idx2 = valid_idxs[k+1]
        v1 = arr[idx1]
        v2 = arr[idx2]
        gap = idx2 - idx1
        if gap > 1:
            for j in range(1, gap):
                alpha = j / gap
                result[idx1 + j] = v1 + alpha * (v2 - v1)
                
    return result

def parse_csv(filepath):
    times = []
    player_data = {p: {"x": [], "y": []} for p in PLAYERS_INFO}
    ball_data = {"x": [], "y": []}

    with open(filepath, mode='r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = list(reader)

    for r in rows:
        if not r or not r[0].strip():
            continue
        try:
            t = float(r[0].replace(',', '.'))
        except ValueError:
            continue
        times.append(t)

        for p_name, info in PLAYERS_INFO.items():
            cx, cy = info["col_x"], info["col_y"]
            vx = float(r[cx].replace(',', '.')) if cx < len(r) and r[cx].strip() != '' else None
            vy = float(r[cy].replace(',', '.')) if cy < len(r) and r[cy].strip() != '' else None
            player_data[p_name]["x"].append(vx)
            player_data[p_name]["y"].append(vy)

        bcx, bcy = BALL_INFO["col_x"], BALL_INFO["col_y"]
        b_vx = float(r[bcx].replace(',', '.')) if bcx < len(r) and r[bcx].strip() != '' else None
        b_vy = float(r[bcy].replace(',', '.')) if bcy < len(r) and r[bcy].strip() != '' else None
        ball_data["x"].append(b_vx)
        ball_data["y"].append(b_vy)

    cleaned_players = {}
    for p_name, data in player_data.items():
        cleaned_players[p_name] = {
            "x": clean_series(data["x"]),
            "y": clean_series(data["y"]),
            "team": PLAYERS_INFO[p_name]["team"],
            "number": PLAYERS_INFO[p_name]["number"],
            "pos": PLAYERS_INFO[p_name]["pos"]
        }

    cleaned_ball = {
        "x": clean_series(ball_data["x"]),
        "y": clean_series(ball_data["y"])
    }

    # Calculate ball velocity and 3D parabola height z
    bx = cleaned_ball["x"]
    by = cleaned_ball["y"]
    bz = []
    for i in range(len(bx)):
        prev_i = max(0, i-1)
        dx = bx[i] - bx[prev_i]
        dy = by[i] - by[prev_i]
        speed = math.sqrt(dx*dx + dy*dy)
        bz.append(15.0 + speed * 1.8)
    cleaned_ball["z"] = bz

    # Calculate overall bounds
    all_x = []
    all_y = []
    for p in cleaned_players.values():
        all_x.extend(p["x"])
        all_y.extend(p["y"])
    all_x.extend(cleaned_ball["x"])
    all_y.extend(cleaned_ball["y"])

    output = {
        "times": times,
        "fps": 60,
        "duration": float(times[-1] - times[0]),
        "total_frames": len(times),
        "players": cleaned_players,
        "ball": cleaned_ball,
        "bounds": {
            "min_x": min(all_x) - 100,
            "max_x": max(all_x) + 100,
            "min_y": min(all_y) - 100,
            "max_y": max(all_y) + 100
        }
    }

    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "tracking_data.json"), "w", encoding="utf-8") as f_out:
        json.dump(output, f_out, indent=2)

    print(f"Processed {len(times)} frames across {times[-1]:.2f} seconds.")
    print(f"Bounds: X [{min(all_x):.1f}, {max(all_x):.1f}], Y [{min(all_y):.1f}, {max(all_y):.1f}]")
    print("Saved tracking_data.json successfully!")

if __name__ == "__main__":
    parse_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "player_tracking.csv"))
