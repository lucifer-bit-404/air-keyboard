import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import unittest
import config
from state_machine import KeyStateMachine

def run(m, steps, t=0, key="a"):
    out = []
    for i, r in enumerate(steps):
        out += [(e.kind, e.key) for e in m.update(t + i * 33, key, r)]
    return out

class PinchTests(unittest.TestCase):
    def test_hysteresis(self):
        out = run(KeyStateMachine(), [1, .2, .2, .35, .2, .41, .5])
        self.assertEqual(out, [("down", "a"), ("up", "a")])

    def test_debounce(self):
        self.assertEqual(run(KeyStateMachine(), [1, .2, 1, .2, 1]), [])

    def test_cooldown(self):
        m = KeyStateMachine()
        press = [1, .2, .2, 1]
        self.assertEqual(len(run(m, press)), 2)
        self.assertEqual(run(m, press, t=100), [])
        self.assertEqual(len(run(m, press, t=1000)), 2)

    def test_entering_pinched_does_nothing(self):
        self.assertEqual(run(KeyStateMachine(), [.1, .1, .1]), [])

    def test_hand_lost_releases(self):
        self.assertEqual(run(KeyStateMachine(), [1, .2, .2, None])[-1], ("up", "a"))

    def test_max_hold(self):
        n = config.MAX_HOLD_MS // 33 + 3
        self.assertEqual(run(KeyStateMachine(), [1] + [.2] * n), [("down", "a"), ("up", "a")])

    def test_key_latched_during_pinch(self):
        m = KeyStateMachine()
        m.update(0, "a", 1.0)
        m.update(33, "s", .35)
        m.update(66, "s", .2)
        self.assertEqual(m.update(99, "s", .2)[0].key, "a")

    def test_gate_blocks(self):
        m = KeyStateMachine()
        for i, r in enumerate([1, .2, .2]):
            self.assertEqual(m.update(i * 33, "a", r, gate_ok=False), [])

    def test_dwell_fires_once(self):
        out = run(KeyStateMachine(dwell=True), [1] * 90)
        self.assertEqual(out, [("down", "a"), ("up", "a")])

if __name__ == "__main__":
    unittest.main()
