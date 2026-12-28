"""Fast checks on the public evidence. No device access or recordings."""

from pathlib import Path
import json, math

p = Path(__file__).parent


def read(name):
    return json.loads((p / (name + ".json")).read_text())


events = read("gates")
for case in ("speech", "quiet"):
    d = read(case)
    assert d["full"] and d["seconds"] == 34 and max(d["peaks"]) - min(d["peaks"]) <= 7
    for name, row in d["rows"].items():
        levels = row["levels"]
        assert len(levels) == (512000 - max(4,d["lag"])) // 320
        for l, r, k in [(4, 11, "far"), (13, 17, "gap"), (19, 27, "second")]:
            rms = 10 * math.log10(
                sum(10 ** (v / 10) for v in levels[l * 50 : r * 50]) / ((r - l) * 50)
            )
            assert abs(rms - row[k]) < 0.06
        if name in ("neural", "aec3", "xmos"):
            group = events[case + "-" + name]
            assert not group["0.012"]
            for t in group["0.001"]:
                assert 4 <= t <= 11 or 19 <= t <= 27
    assert len(events[case + "-xmos"]["0.001"]) == 2
print("OK: both traces, 42 integrated levels, event windows")
