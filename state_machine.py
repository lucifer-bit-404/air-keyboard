"""Hover, hysteresis pinch, debounce, cooldown and dwell. No I/O."""
from dataclasses import dataclass
import config
from layout import TOGGLE

@dataclass(frozen=True)
class Event:
    kind: str   # "down" | "up" | "toggle"
    key: str
    t_ms: float

class KeyStateMachine:
    def __init__(self, dwell=False):
        self.dwell = dwell
        self.last_fire = {}
        self.hover = self.held = None
        self.reset()

    def reset(self):
        """Forget the gesture. The hand must be seen open before the next press."""
        self.hover = self.held = None
        self.pinched = self.ready = False
        self.count = 0
        self.hover_since = self.down_at = 0.0
        self.dwell_done = False

    def release(self, now):
        key, self.held = self.held, None
        return [Event("up", key, now)] if key else []

    def _fire(self, now):
        key = self.hover
        if now - self.last_fire.get(key, -1e9) < config.COOLDOWN_MS:
            return []
        self.last_fire[key] = now
        if key == TOGGLE:
            return [Event("toggle", key, now)]
        self.held, self.down_at = key, now
        return [Event("down", key, now)]

    def update(self, now, hit, ratio, gate_ok=True):
        if ratio is None:  # hand lost
            events = self.release(now)
            self.reset()
            return events
        if self.pinched:
            if ratio > config.PINCH_OFF:
                self.pinched, self.ready, self.count = False, True, 0
                self.dwell_done = True
                return self.release(now)
            if self.held and now - self.down_at >= config.MAX_HOLD_MS:
                return self.release(now)
            return []
        if ratio > config.PINCH_OFF:
            self.ready = True
        if ratio >= config.PINCH_FREEZE and hit != self.hover:
            self.hover, self.hover_since, self.dwell_done = hit, now, False
        self.count = self.count + 1 if ratio < config.PINCH_ON else 0
        if self.ready and self.count >= config.DEBOUNCE_FRAMES:
            self.pinched, self.dwell_done = True, True
            return self._fire(now) if self.hover and gate_ok else []
        if (self.dwell and self.ready and gate_ok and self.hover and not self.dwell_done
                and ratio >= config.PINCH_FREEZE and now - self.hover_since >= config.DWELL_MS):
            self.dwell_done = True
            return self._fire(now) + self.release(now)
        return []
