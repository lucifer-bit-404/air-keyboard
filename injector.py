"""pydirectinput wrapper: worker thread, kill switch, rate limit, CSV log."""
import collections
import csv
import os
import queue
import sys
import threading
import time

import config

HERE = os.path.dirname(os.path.abspath(__file__))
# pydirectinput 1.0.4 has no numpad entries; add the hardware scan codes.
NUMPAD_SCANCODES = [0x52, 0x4F, 0x50, 0x51, 0x4B, 0x4C, 0x4D, 0x47, 0x48, 0x49]
VK_F6, VK_F7, VK_F8, VK_F12 = 0x75, 0x76, 0x77, 0x7B

def _load_backend():
    import pydirectinput
    pydirectinput.PAUSE = 0          # default 0.1 s adds latency
    pydirectinput.FAILSAFE = False   # replaced by corner_hit(); must never block key-up
    for digit, code in enumerate(NUMPAD_SCANCODES):
        pydirectinput.KEYBOARD_MAPPING[f"numpad{digit}"] = code
    return pydirectinput

class WinInput:
    """Global hotkeys and mouse-corner check. Does nothing outside Windows."""
    def __init__(self):
        self.user32 = None
        self.was_down = set()
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes
            self.ctypes, self.wintypes = ctypes, wintypes
            self.user32 = ctypes.windll.user32

    def pressed(self, vk):
        """True once per physical press."""
        if not self.user32:
            return False
        state = self.user32.GetAsyncKeyState(vk)
        down = bool(state & 0x8000)
        edge = (down and vk not in self.was_down) or bool(state & 1)
        (self.was_down.add if down else self.was_down.discard)(vk)
        return edge

    def corner_hit(self):
        if not self.user32:
            return False
        p = self.wintypes.POINT()
        if not self.user32.GetCursorPos(self.ctypes.byref(p)):
            return False
        w, h = self.user32.GetSystemMetrics(0), self.user32.GetSystemMetrics(1)
        m = config.CORNER_MARGIN_PX
        return (0 <= p.x <= m or w - 1 - m <= p.x < w) and (0 <= p.y <= m or h - 1 - m <= p.y < h)

class Injector:
    def __init__(self, dry_run, backend=None, log_path=None):
        self.dry_run = dry_run
        self.backend = None if dry_run else (backend or _load_backend())
        self.armed = dry_run       # live mode starts paused
        self.killed = False
        self.held = set()
        self.recent = collections.deque()
        self.last = None           # (key, latency_ms)
        self.lock = threading.RLock()
        self.q = queue.Queue()
        path = log_path or os.path.join(HERE, config.LOG_PATH)
        new = not os.path.exists(path)
        self.file = open(path, "a", newline="")
        self.log = csv.writer(self.file)
        if new:
            self.log.writerow(["time", "key", "mode", "latency_ms"])
        self.worker = threading.Thread(target=self._run, daemon=True)
        self.worker.start()

    def submit(self, event, t_capture):
        if not self.killed:
            self.q.put((event, t_capture))

    def set_armed(self, armed):
        with self.lock:
            self.armed = armed and not self.killed
            if not self.armed:
                self.release_all()

    def kill(self, reason):
        with self.lock:
            if not self.killed:
                print(f"KILL SWITCH: {reason}")
            self.killed, self.armed = True, False
            self.release_all()

    def release_all(self):
        with self.lock:
            for key in list(self.held):
                try:
                    self.backend.keyUp(key)
                except Exception as exc:
                    print(f"Could not release {key}: {exc}")
                self.held.discard(key)

    def _run(self):
        while True:
            item = self.q.get()
            if item is None:
                return
            try:
                self._handle(*item)
            except Exception as exc:
                self.kill(f"injection error: {exc}")

    def _handle(self, event, t_capture):
        with self.lock:
            if self.killed:
                return
            if event.kind == "up":
                if event.key in self.held:
                    self.backend.keyUp(event.key)
                    self.held.discard(event.key)
                return
            now = time.perf_counter()
            self.recent.append(now)
            while now - self.recent[0] > 10:
                self.recent.popleft()
            if len(self.recent) > config.MAX_KEYS_PER_10S:
                self.kill("key rate limit exceeded")
                return
            mode = "dry" if self.dry_run else "live" if self.armed else "paused"
            if mode == "live":
                self.held.add(event.key)   # record first, so a failure still releases
                self.backend.keyDown(event.key)
            latency = time.perf_counter() * 1000 - t_capture
            self.last = (event.key, latency)
            print(f"[{mode}] {event.key:<10} {latency:6.1f} ms")
            self.log.writerow([time.strftime("%H:%M:%S"), event.key, mode, f"{latency:.1f}"])
            self.file.flush()

    def close(self):
        self.q.put(None)
        self.worker.join(timeout=2)
        self.release_all()
        self.file.close()
