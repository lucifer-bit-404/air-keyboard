import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import unittest
from layout import Layout, TOGGLE

class LayoutTests(unittest.TestCase):
    def test_39_keys(self):
        lay, names = Layout(), set()
        for _ in range(2):
            names |= {k.name for k in lay.keys}
            lay.toggle()
        self.assertEqual(len(names - {TOGGLE}), 39)

    def test_centres_hit_and_gaps_miss(self):
        for mode in ("abc", "123"):
            lay = Layout(mode)
            for k in lay.keys:
                self.assertEqual(lay.hit((k.x0 + k.x1) / 2, (k.y0 + k.y1) / 2), k.name)
                self.assertIsNone(lay.hit(k.x0, k.y0))
            self.assertIsNone(lay.hit(0.5, 0.1))

if __name__ == "__main__":
    unittest.main()
