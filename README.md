# Air Keyboard (experimental)

## Setup (Windows, Python 3.11 recommended)
```
git clone <repo-url> air-keyboard
cd air-keyboard
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m unittest -v
python main.py --dry-run
```
The first run downloads `hand_landmarker.task` (internet needed once).

## Use
Point with your index finger, pinch thumb and index to press, open to release.
Live mode (`python main.py`) starts **paused**: click the target app, then press F8.

| Key | Action |
|---|---|
| F6 | Calibrate the virtual plane (hold your hand at typing distance) and enable the depth gate |
| F7 | Depth gate on/off |
| F8 | Arm / pause |
| F12 | Kill and exit |
| Esc | Exit (only while the overlay has focus) |

Flags: `--dry-run --camera 1 --fps 30 --layout 123 --dwell --trial`

**Abort:** F12, or push the physical mouse into any corner of the primary screen. More than
40 presses in 10 s also trips the kill switch. On some laptops F-keys need Fn.

## Limits
- The depth gate uses apparent palm size, not true depth. Tilting your hand can block it.
- Turn **NumLock on**, or numpad digits act as arrows and navigation keys.
- Apps running as administrator ignore input unless this also runs as administrator.
- Do not use in games with anti-cheat; injected input may break their rules.

## 12-key validation (before full A-Z)
Keys: W A S D, 1 2 3 4 5 0, Space, Backspace.

1. **Idle false positives:** run `--dry-run`, move your open and relaxed hand over the keys
   for 2 minutes without intending to press. Count logged presses. Goal: 0 or 1.
2. **Accuracy:** run `python main.py --trial` (5 rounds, 60 targets). Switch ABC/123 by
   pinching the toggle key. Keep a manual tally of pinches that registered nothing.
   Goal: first-try at least 90%, wrong presses under 5%.
3. **Latency:** check `keys.csv`. It measures from frame read to key send, so camera
   exposure and driver delay are extra. Goal: median under 80 ms.
4. **Live:** in Notepad with NumLock on, type `wasd 12340`, then Backspace.
5. **Abort:** confirm both F12 and the mouse corner stop it.

Delete `keys.csv` between test sessions. Goals above are starting targets, not measured results.

## Tuning
All constants are in `config.py`. Missed pinches: raise `PINCH_ON`. Accidental presses:
lower it or raise `DEBOUNCE_FRAMES`. Jitter: lower `EMA_ALPHA_TIP`.
