"""Camera + MediaPipe HandLandmarker on a background thread."""
import math
import os
import sys
import threading
import time
import urllib.request
from dataclasses import dataclass

import cv2
import mediapipe as mp

import config

HERE = os.path.dirname(os.path.abspath(__file__))

@dataclass
class Sample:
    seq: int
    frame: object
    t_capture: float          # ms, time.perf_counter based
    tip: tuple = None         # smoothed, normalized (x, y)
    ratio: float = None       # smoothed pinch / palm
    palm: float = None        # palm length / frame height

def now_ms():
    return time.perf_counter() * 1000

def _ema(prev, new, a):
    return new if prev is None else a * new + (1 - a) * prev

def ensure_model():
    path = os.path.join(HERE, config.MODEL_PATH)
    if not os.path.exists(path):
        print("Downloading hand landmark model...")
        urllib.request.urlretrieve(config.MODEL_URL, path + ".part")
        os.replace(path + ".part", path)
    return path

class Tracker(threading.Thread):
    def __init__(self, camera=0, fps=config.TARGET_FPS):
        super().__init__(daemon=True)
        vision = mp.tasks.vision
        # Buffer-based loading avoids Windows path problems.
        with open(ensure_model(), "rb") as f:
            model = f.read()
        self.detector = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_buffer=model),
            running_mode=vision.RunningMode.VIDEO, num_hands=1,
            min_hand_detection_confidence=0.6, min_tracking_confidence=0.6))
        self.cap = cv2.VideoCapture(camera, cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY)
        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open camera {camera}")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_W)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_H)
        self.cap.set(cv2.CAP_PROP_FPS, fps)
        self.period = 1.0 / fps
        self.latest = None
        self.error = None
        self.fps = 0.0
        self.running = True

    def run(self):
        seq, last_ts, prev_t = 0, -1, None
        tip_x = tip_y = ratio = None
        try:
            while self.running:
                start = time.perf_counter()
                ok, frame = self.cap.read()
                if not ok:
                    raise RuntimeError("Camera read failed")
                t = now_ms()
                frame = cv2.flip(frame, 1)  # mirror, so movement feels natural
                h, w = frame.shape[:2]
                image = mp.Image(image_format=mp.ImageFormat.SRGB,
                                 data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                last_ts = max(int(t), last_ts + 1)  # must strictly increase
                result = self.detector.detect_for_video(image, last_ts)
                seq += 1
                sample = Sample(seq, frame, t)
                if result.hand_landmarks:
                    lm = result.hand_landmarks[0]
                    def dist(a, b):
                        return math.hypot((lm[a].x - lm[b].x) * w, (lm[a].y - lm[b].y) * h)
                    palm = dist(0, 9)
                    if palm > 1:
                        tip_x = _ema(tip_x, lm[8].x, config.EMA_ALPHA_TIP)
                        tip_y = _ema(tip_y, lm[8].y, config.EMA_ALPHA_TIP)
                        ratio = _ema(ratio, dist(4, 8) / palm, config.EMA_ALPHA_PINCH)
                        sample.tip, sample.ratio, sample.palm = (tip_x, tip_y), ratio, palm / h
                if sample.tip is None:
                    tip_x = tip_y = ratio = None
                if prev_t:
                    self.fps = _ema(self.fps or None, 1000 / max(t - prev_t, 1), 0.1)
                prev_t = t
                self.latest = sample
                time.sleep(max(0.0, self.period - (time.perf_counter() - start)))
        except Exception as exc:
            self.error = exc

    def close(self):
        self.running = False
        self.join(timeout=2)
        if not self.is_alive():
            self.cap.release()
            self.detector.close()
