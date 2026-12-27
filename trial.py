"""12-key validation scoring."""
import random
import time

BLOCKS = [["w", "a", "s", "d"], [f"numpad{d}" for d in "123450"], ["space", "backspace"]]

class Trial:
    def __init__(self, reps=5):
        self.targets = []
        for _ in range(reps):
            for block in BLOCKS:
                self.targets += random.sample(block, len(block))
        self.i = self.wrong = self.first_try = 0
        self.missed = False
        self.start = None

    @property
    def done(self):
        return self.i >= len(self.targets)

    def press(self, key):
        if self.done:
            return
        self.start = self.start or time.time()
        if key == self.targets[self.i]:
            self.first_try += not self.missed
            self.i, self.missed = self.i + 1, False
        else:
            self.wrong += 1
            self.missed = True

    def status(self):
        if not self.done:
            return f"TARGET: {self.targets[self.i].upper()}  ({self.i}/{len(self.targets)}, wrong {self.wrong})"
        return "DONE: " + self.summary()

    def summary(self):
        presses = self.i + self.wrong
        return (f"targets {self.i}/{len(self.targets)}, first-try {self.first_try}/{self.i}, "
                f"wrong presses {self.wrong}/{presses}")
