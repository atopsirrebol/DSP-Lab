"""Create a 50-second low-level reference using note 14's private speech/play.wav."""

from pathlib import Path
import numpy as np, soundfile as sf, sys

F = 16000
src, hz = sf.read(sys.argv[1], dtype="int16")
assert hz == F and src.shape == (32 * F,) and max(abs(src.astype(int))) <= 63
x = np.zeros(50 * F, "int16")
for t in (1, 48):
    j = 1 if t == 1 else 30
    x[t * F : t * F + 6400] = src[j * F : j * F + 6400]
for t, d in [(2, 8), (17, 10), (32, 7), (40, 7)]:
    x[t * F : (t + d) * F] = src[2 * F : (2 + d) * F]
for t, hz in [(11, 750), (27, 440), (36, 900), (44, 900)]:
    n = np.arange(3200)
    x[t * F : t * F + 3200] = np.rint(
        60 * np.sin(2 * np.pi * n * hz / F) * np.hanning(len(n))
    )
with open(sys.argv[2], "xb") as f:
    sf.write(f, x, F, format="WAV")
