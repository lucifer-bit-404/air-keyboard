import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import tempfile
import unittest
from injector import Injector
from state_machine import Event

class Fake:
    def __init__(self):
        self.calls = []
    def keyDown(self, k):
        self.calls.append(("down", k))
    def keyUp(self, k):
        self.calls.append(("up", k))

class InjectorTests(unittest.TestCase):
    def test_paused_sends_nothing_and_kill_releases(self):
        with tempfile.TemporaryDirectory() as d:
            fake = Fake()
            inj = Injector(False, backend=fake, log_path=os.path.join(d, "k.csv"))
            inj._handle(Event("down", "a", 0), 0)
            self.assertEqual(fake.calls, [])
            inj.set_armed(True)
            inj._handle(Event("down", "b", 0), 0)
            inj.kill("test")
            inj._handle(Event("down", "c", 0), 0)
            inj.close()
            self.assertEqual(fake.calls, [("down", "b"), ("up", "b")])

if __name__ == "__main__":
    unittest.main()
