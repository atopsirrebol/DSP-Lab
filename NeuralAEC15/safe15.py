"""Causal protection for the low-level L16K6Ch signal path, 256 samples at 16 kHz."""

from pathlib import Path
import sys
import numpy as np
from collections import deque

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "NeuralAEC13"))
from array13 import Engine, Beam, H, F


def pcm(y, gain=1):
    return np.clip(np.rint(y * gain * 32768), -32768, 32767).astype("<i2")


class Safe:
    def __init__(self):
        self.engine = Engine()
        self.ref = deque(maxlen=12)
        self.hold = 0
        self.mix = 1.0

    def push(self, x, m):
        # Fixed scale for the calibrated low-level capture, not an AGC.
        e, b, y, r = self.engine.push(32 * x, 32 * m)
        b = b / 32
        y = y / 32
        self.ref.append(float(np.mean(x * x)))
        # Keep a 192 ms far-end memory. Microphone dominance is a
        # conservative fail-open condition, not an independent VAD.
        power = max(self.ref)
        if power < 1e-9 or np.median(np.mean(m * m, axis=0)) > max(3e-8, 0.16 * power):
            self.hold = 10
        target = 1.0 if self.hold else 0.32
        self.hold = max(0, self.hold - 1)
        old = self.mix
        self.mix = max(target, self.mix - 0.1)
        mix = np.linspace(old, self.mix, H)
        return b, y, 0.32 * b + 0.68 * y, mix * b + (1 - mix) * y, r
