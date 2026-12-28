"""Regression checks using only public summaries and synthetic inputs."""

from safe15 import *
from export15 import export
import tempfile, json, soundfile as sf

p = Path(__file__).parent


def read(name):
    return json.loads((p / (name + ".json")).read_text())


assert np.array_equal(pcm(np.array([-0.499, 0, 0.499, 0.501]) / 32768), [0, 0, 0, 1])
assert np.array_equal(pcm(np.array([-2.0, 2.0])), [-32768, 32767])
with tempfile.TemporaryDirectory() as d:
    for peak in [0.0, 0.002, 0.98]:
        a = np.linspace(-peak, peak, 3000)
        g = export(d, a)
        y, _ = sf.read(Path(d) / "protected-pcm16.wav")
        assert abs(y).max() < 0.901 and abs(a - y / g).max() <= 0.5001 / 32768 / g
eng = Safe()
for i in range(20):
    r = eng.push(np.zeros(H), np.zeros((H, 4)))
    assert np.max(np.abs(r[3])) == 0
for file in ["voice", "noise"]:
    a = read(file)
    assert (
        a["rows"]["old"]["far"]["zero"] == 100 and a["rows"]["safe"]["far"]["z16"] < 10
    )
    assert a["rows"]["safe"]["clip16"] == 0
    for k, row in a["rows"].items():
        for w, (l, h) in a["windows"].items():
            energy = np.mean(10 ** (np.array(row["level"][20 * l : 20 * h]) / 10))
            assert abs(10 * np.log10(energy) - row[w]["db"]) < 0.061
m = read("mix")
for k in ["weak", "near", "double"]:
    assert m["safe"][k][0] > m["old"][k][0]
print("quantization, silence, gain headroom, power and controlled mix checks passed")
