"""Key geometry and hit-testing in normalized [0, 1] frame coordinates."""
from dataclasses import dataclass
import config

TOGGLE = "toggle"

@dataclass(frozen=True)
class Key:
    name: str   # injector key name
    label: str
    x0: float
    y0: float
    x1: float
    y1: float

    def contains(self, x, y, gap=config.KEY_GAP):
        return self.x0 + gap <= x < self.x1 - gap and self.y0 + gap <= y < self.y1 - gap

def _k(ch):
    return (ch.lower(), ch, 1.0)

def _n(d):
    return (f"numpad{d}", d, 1.0)

def _bottom(label, extra=()):
    return [(TOGGLE, label, 1.5), *extra, ("space", "SPACE", 3.0),
            ("backspace", "BKSP", 1.5), ("enter", "ENTER", 1.5)]

ROWS = {
    "abc": [[_k(c) for c in "QWERTYUIOP"], [_k(c) for c in "ASDFGHJKL"],
            [_k(c) for c in "ZXCVBNM"], _bottom("123")],
    "123": [[_n(c) for c in "789"], [_n(c) for c in "456"],
            [_n(c) for c in "123"], _bottom("ABC", [_n("0")])],
}

class Layout:
    def __init__(self, mode="abc", rect=config.KEYBOARD_RECT):
        self.mode, self.rect = mode, rect
        self._keys = {m: self._build(rows) for m, rows in ROWS.items()}

    def _build(self, rows):
        x0, y0, x1, y1 = self.rect
        height = (y1 - y0) / len(rows)
        keys = []
        for r, row in enumerate(rows):
            total = sum(w for *_, w in row)
            # Each row fills the full width, so shorter rows get wider keys.
            x = x0
            for name, label, w in row:
                width = (x1 - x0) * w / total
                keys.append(Key(name, label, x, y0 + r * height, x + width, y0 + (r + 1) * height))
                x += width
        return keys

    @property
    def keys(self):
        return self._keys[self.mode]

    def hit(self, x, y):
        return next((k.name for k in self.keys if k.contains(x, y)), None)

    def toggle(self):
        self.mode = "123" if self.mode == "abc" else "abc"
