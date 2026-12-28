"""Synthetic checks on the 50 s capture reader. Never opens a sound device."""

import tempfile
from measure import read, Path, np, sf, F, json
from session13 import marker

with tempfile.TemporaryDirectory() as td:
    p = Path(td)
    x = np.zeros(50 * F)
    for sec in [1, 48]:
        x[sec * F : sec * F + 6400] = marker(sec == 48) * 0.01
    a = np.stack([np.roll(x, 80 + i) for i in [900, 900, 0, 1, 2, 3]], 1)
    sf.write(p / "six.wav", a, F)
    sf.write(p / "play.wav", x, F)
    i = 36 * F
    meta = dict(
        ok=True, events=[dict(first=i, decision=i + 960)], cuts=[[39 * F, i + 1600]]
    )
    (p / "events.json").write_text(json.dumps(meta))
    _, m, _, r, _ = read(p)
    assert r["events"][0]["estimate_ms"] == 105 and r["delay"] == 80
    assert r["starts"] == [F + 80 + j for j in range(4)] and r["ppm"] == 0
    print("Synthetic marker alignment and stop timestamp check passed")
