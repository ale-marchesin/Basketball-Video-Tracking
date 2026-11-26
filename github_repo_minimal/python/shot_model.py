#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Modello di "probabilita' di canestro" (xFG%) calibrato sui dati reali LBA
della Frecciarossa Final Eight 2025 (Olimpia Milano - Dolomiti Energia Trentino).

La percentuale NON e' misurata: e' stimata con una curva per zona, corretta per
giocatore usando le sue reali % da 2 e da 3 (Final Eight + stagione regolare,
aggregate per numero di tentativi). Il livello <-> distanza dal canestro.
"""
import json, math, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
STATS_FILE = os.path.join(HERE, "data", "lba_final_eight_2025_shooting.json")

# --- ruoli (da prepare_data.py) e default per ruolo se il dato reale manca ---
ROLES = {
    "Saliou Niang": "F", "Quinn Ellis": "G", "Selom Mawugbe": "C",
    "Myles Cale": "G", "Anthony Lamb": "F", "Zach LeDay": "F/C",
    "Nico Mannion": "PG", "Niccolò Mannion": "PG", "Leandro Bolmaro": "G",
    "Giampaolo Ricci": "F", "Stefano Tonut": "SG",
}
# alias nome-tracking -> nome-anagrafica LBA
ALIAS = {"Nico Mannion": "Niccolò Mannion"}

# default (2P%, 3P%) per ruolo (medie lega realistiche)
ROLE_DEFAULT = {"C": (0.60, 0.20), "F/C": (0.57, 0.27), "F": (0.53, 0.33),
                "G": (0.50, 0.37), "SG": (0.50, 0.38), "PG": (0.48, 0.37)}

# riferimento lega (per normalizzare il fattore 2 punti)
LG_2P, LG_3P = 0.52, 0.35
ARC = 6.75          # metri: linea da 3 FIBA
DECAY_3P = 0.13     # decadimento esponenziale oltre l'arco (per metro)


def _pooled(fe, rs):
    """percentuale aggregata per numero di tentativi tra Final Eight e stagione."""
    made = att = 0.0
    for d in (fe, rs):
        if d and d.get("pct") is not None and d.get("att"):
            made += d["pct"] / 100.0 * d["att"]
            att += d["att"]
    if att == 0:
        return None, 0
    return made / att, int(att)


def load_players():
    data = json.load(open(STATS_FILE, encoding="utf-8"))
    out = {}
    for name, v in data.items():
        fe = v.get("final_eight_2025", {})
        rs = v.get("regular_season_2024_25", {})
        p2, a2 = _pooled(fe.get("p2"), rs.get("p2"))
        p3, a3 = _pooled(fe.get("p3"), rs.get("p3"))
        role = ROLES.get(name, "F")
        d2, d3 = ROLE_DEFAULT[role]
        out[name] = {
            "team": v["team"], "role": role,
            "p2": p2 if p2 is not None else d2, "p2_real": p2 is not None,
            "p3": p3 if p3 is not None else d3, "p3_real": p3 is not None,
            "a2": a2, "a3": a3,
        }
    # aggiungi alias (nomi usati nel tracking)
    for alias, real in ALIAS.items():
        if real in out and alias not in out:
            out[alias] = dict(out[real])
    return out


def xfg(distance_m, p2, p3):
    """probabilita' di canestro (0..1) a 'distance_m' metri dal canestro."""
    d = max(0.0, float(distance_m))
    if d < ARC:
        if d <= 1.5:
            base = 0.62
        else:
            t = (d - 1.5) / (ARC - 1.5)
            base = 0.55 - (0.55 - 0.40) * t
        factor = min(1.5, max(0.55, p2 / LG_2P))
        v = base * factor
    else:
        v = p3 * math.exp(-DECAY_3P * (d - ARC))
    return max(0.02, min(0.85, v))


def zone_label(distance_m):
    d = distance_m
    if d <= 1.5:   return "APPOGGIO"
    if d <= 5.0:   return "PITTURATO" if d <= 3.0 else "MEDIO"
    if d < ARC:    return "MEDIO LUNGO"
    if d < 8.6:    return "DA 3"
    return "DA 3 LUNGO"


if __name__ == "__main__":
    players = load_players()
    print(f"{'Giocatore':20s} {'ruolo':6s} {'2P%':>6s}{'(reale)' if True else '':>0s} {'3P%':>6s}  note")
    for n, p in sorted(players.items()):
        print(f"{n:20s} {p['role']:6s} {p['p2']*100:6.1f}  {p['p3']*100:6.1f}   "
              f"{'2P reale' if p['p2_real'] else '2P default'} / {'3P reale' if p['p3_real'] else '3P default'}")
    print("\nxFG% per Cale e Mawugbe a varie distanze:")
    cale = players["Myles Cale"]; maw = players["Selom Mawugbe"]
    for d in [0.5, 2, 4, 6, 6.75, 7.75, 9, 10, 12]:
        print(f"  d={d:5.2f} m  Cale={xfg(d, cale['p2'], cale['p3'])*100:5.1f}%   "
              f"Mawugbe={xfg(d, maw['p2'], maw['p3'])*100:5.1f}%   ({zone_label(d)})")
