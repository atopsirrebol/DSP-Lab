"""Local float master + headroom checked 16-bit export; never changes speaker gain."""

from pathlib import Path
import sys
import numpy as np
import soundfile as sf


def export(folder, samples, sr=16000):
    out = Path(folder)
    out.mkdir(exist_ok=True, parents=True)
    peak = float(np.max(abs(samples)))
    if not np.isfinite(peak) or peak >= 1:
        raise ValueError("invalid master level")
    gain = min(16.0, 0.90 / max(peak, 1e-12))
    q = np.rint(samples * gain * 32768).astype("<i2")
    sf.write(out / "protected-float.wav", samples, sr, subtype="FLOAT")
    sf.write(out / "protected-pcm16.wav", q, sr, subtype="PCM_16")
    print("private PCM gain", gain, "peak", int(np.max(abs(q))))
    return gain
