# Sports Video Tracking — versione minimale

**Codice (`python/`) + CSV di tracking iniziale (`data/player_tracking.csv`).** Nient'altro.

## Struttura
```
.
├── python/                      # tutti gli script .py (nomi = funzione)
├── data/player_tracking.csv     # tracking iniziale (10 giocatori + palla)
├── requirements.txt
├── .gitignore
└── README.md
```

## Requisiti
Python 3.10+, **ffmpeg/ffprobe**, `pip install -r requirements.txt`.

## ⚠️ Non è una pipeline riproducibile "as-is"

Questa versione **pubblica il codice**, non garantisce di rigenerare l'output. Perché funzioni
serve **la stessa registrazione, identica, dallo stesso punto di partenza** (stesso frame
iniziale, stessa durata, stessa camera/angolo/risoluzione 1834×1028 @60fps) e i **dati
aggiuntivi** che qui non sono inclusi:

- il **video originale** (`Sequenza 01_1.mp4`);
- il modello **`yolo11n.pt`** (Ultralytics);
- la **calibrazione campo** (`H_court.npy`, `H_frame0.npy`, punti);
- i **JSON generati** dalla pipeline in `data/` (`tracking_data.json`, `detections.json`,
  `tracks.json`, `camera_motion.npz`, `perfect_feet_trajectories.json`, `possession.json`…).

Senza questi, molti script non partono. In più ci sono **parametri hardcoded** legati a
quel video specifico (`N=488/404`, `WIDTH/HEIGHT`, `FPS`, soglie, `H_REF`, `EXCLUDE`/`ASSIGN`,
nomi giocatori, squadre). Cambiando registrazione vanno adattati.

## Esecuzione (solo se aggiungi i dati mancanti)
Questa variante minimale NON contiene video/calibrazione/modello/output. Per far girare:
aggiungi `video/`, `calibration/`, `models/`, `output/` e i JSON richiesti (o usa `github_repo/`
completa). Esegui dalla root. Esempio (pipeline CSV-ancorata):
```bash
python3 python/csv_to_tracking_data.py
python3 python/detect_persons_ball_yolo.py
python3 python/stabilize_camera.py
python3 python/refine_tracking_csv_anchored.py
python3 python/build_feet_trajectories.py
python3 python/render_tracking_overlay.py
```

## Onestà
- Tracking **non perfetto** (punti falsi, scambi identità, palla persa); accuratezza non misurata.
- `data/player_tracking.csv` contiene **nomi/posizioni di persone**; verifica diritti/dati
  personali prima di pushare. Video, loghi e modelli **non inclusi**. Verifica diritti sul video.
- Scegli una licenza per il codice.

> Hai anche la versione completa e organizzata in `github_repo/` se preferisci vedere
> tutte le cartelle.
