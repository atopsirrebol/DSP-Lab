"""Counterfactual known-target mix. XMOS has no access to injected near input."""

from measure import *

p = Path(sys.argv[1])
x, m, _, _ = load(p)
s = np.fromfile(sys.argv[2], "<f8").reshape(-1, 2)[19 * F : 23 * F, 1]
target = np.zeros_like(x)
target[4 * F : 8 * F] = s / np.std(s) * 0.00025
target[13 * F : 17 * F] = s / np.std(s) * 0.001
target[20 * F : 24 * F] = s / np.std(s) * 0.001
m = m + target[:, None]
a = np.stack([aec3(sys.argv[3], x, v) for v in m.T], 1)
old = Engine()
safe = Safe()
raw = Beam()
we = Beam()
ys = []
for i in range(0, len(x), H):
    j = slice(i, i + H)
    _, base, legacy, _ = old.push(x[j], m[j])
    lin, scaled, floor, final, r = safe.push(x[j], m[j])
    ys.append(
        [
            raw.push(m[j], r["angle"]),
            base,
            legacy,
            lin,
            scaled,
            floor,
            final,
            we.push(a[j], r["angle"]),
        ]
    )
d = {}
for method, v in zip(
    ["raw", "base", "old", "linear", "scaled", "floor", "safe", "aec3"],
    np.concatenate(ys, axis=1)[:, 4:],
):
    d[method] = {}
    for name, t in [("weak", 4), ("near", 13), ("double", 20)]:
        j = slice(t * F, (t + 4) * F)
        y = v[j]
        u = target[j]
        d[method][name] = [
            round(db(u) - db(u - y), 2),
            round(db(u) - db(u - pcm(y, 16).astype(float) / 524288), 2),
            round(db(y) - db(u), 2),
        ]
    print(method, d[method])
Path("mix.json").write_text(json.dumps(d))
