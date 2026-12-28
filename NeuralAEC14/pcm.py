import soundfile as sf, numpy as np
from pathlib import Path
import sys

out = Path(sys.argv[2])
out.mkdir(exist_ok=True)
for case in ["speech", "quiet"]:
    for method in ["neural", "aec3", "xmos"]:
        x, sr = sf.read(Path(sys.argv[1]) / case / "derived" / (method + ".wav"))
        sf.write(
            out / (case + "-" + method + ".wav"),
            np.clip(np.rint(x * 32768), -32768, 32767).astype("<i2"),
            sr,
            subtype="PCM_16",
        )
