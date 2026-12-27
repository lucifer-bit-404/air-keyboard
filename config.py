"""All tunable constants."""
FRAME_W, FRAME_H, TARGET_FPS = 960, 540, 30
EMA_ALPHA_TIP = 0.5        # higher = less lag, more jitter
EMA_ALPHA_PINCH = 0.6
PINCH_ON = 0.28            # thumb-index distance / palm length
PINCH_OFF = 0.42
PINCH_FREEZE = 0.45        # below this the hovered key is locked
DEBOUNCE_FRAMES = 2        # consecutive frames below PINCH_ON
COOLDOWN_MS = 220          # per key
MAX_HOLD_MS = 600          # force key-up
DWELL_MS = 900             # used with --dwell
GATE_TOLERANCE = 0.15      # palm may be this much smaller than calibrated
KEY_GAP = 0.006            # dead zone around each key (normalized)
KEYBOARD_RECT = (0.04, 0.34, 0.96, 0.94)  # x0, y0, x1, y1
CORNER_MARGIN_PX = 8
MAX_KEYS_PER_10S = 40      # more than this trips the kill switch
WINDOW_ALPHA = 215         # 0-255
MODEL_PATH = "hand_landmarker.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/1/hand_landmarker.task")
LOG_PATH = "keys.csv"
