from safe15 import *
import soundfile as sf, json
from session13 import locate, load
from array13 import db

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "NeuralAEC14"))
from bench import aec3


def read(p):
    if not (p / "events.json").exists():
        x, m, b, _ = load(p)
        return x, m, b, {}, dict(far=(4, 11), gap=(13, 17), second=(19, 27))
    meta = json.loads((p / "events.json").read_text())
    a, s = sf.read(p / "six.wav")
    x, f = sf.read(p / "play.wav")
    assert (
        meta["ok"]
        and s == f == F
        and a.shape == (50 * F, 6)
        and len(x) == 50 * F
        and abs(a).max() < 0.9999
    )

    # Two independently verified pilot pairs suffice for a common clock.
    # Never move channels individually. Retain missing markers as nulls.
    def pilots(rev):
        found = []
        for v in a[:, 2:].T:
            try:
                found.append(int(locate(v, rev)[0]))
            except ValueError:
                found.append(None)
        return found

    start, end = pilots(0), pilots(1)
    good = [j for j in range(4) if start[j] is not None and end[j] is not None]
    if len(good) < 2 or 0 not in good:
        raise ValueError("require two paired markers including CH2")
    spans = [end[j] - start[j] for j in good]
    ratio = float(np.median(spans) / (47 * F))
    if (
        abs(ratio - 1) > 0.0015
        or np.ptp(spans) > 7
        or any(np.ptp([v[j] for j in good]) > 7 for v in (start, end))
    ):
        raise ValueError("pilot geometry inconsistent")
    delay = int(start[0] - F)
    meta.update(
        delay=delay,
        ppm=float((ratio - 1) * 1e6),
        starts=start,
        ends=end,
    )
    idx = start[0] + (np.arange(len(x)) - F - 128) * ratio
    y = np.array([np.interp(idx, np.arange(len(x)), v, left=0, right=0) for v in a.T]).T
    assert len(meta["cuts"]) == len(meta["events"])
    for ev, (_, i) in zip(meta["events"], meta["cuts"]):
        ev["cut"] = i
        ev["estimate_ms"] = round((i + delay - ev["first"]) * 1000 / F, 2)
    return (
        x,
        y[:, 2:],
        y[:, 0],
        meta,
        dict(far=(3, 9), near=(12, 16), double=(18, 26), gap=(29, 31)),
    )


def analyze(p, exe):
    x, m, b, meta, windows = read(p)
    n = len(x) // H * H
    a = np.stack([aec3(exe, x[:n], v[:n]) for v in m.T], 1)
    old = Engine()
    safe = Safe()
    raw = Beam()
    we = Beam()
    blocks = []
    updates = []
    for i in range(0, n, H):
        j = slice(i, i + H)
        _, base, legacy, row = old.push(x[j], m[j])
        lin, scaled, floor, final, r = safe.push(x[j], m[j])
        updates.append([row["mu"] > 0, r["mu"] > 0])
        blocks.append(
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
    names = ["raw", "base", "old", "linear", "scaled", "floor", "safe", "aec3"]
    signals = dict(zip(names, np.concatenate(blocks, axis=1)[:, 4:]))
    from export15 import export

    meta["exportGain"] = export(p / "note15", signals["safe"])
    lag = 0
    if "near" in windows:
        u = signals["raw"][12 * F : 16 * F]
        v = b[12 * F : 16 * F]
        l = np.arange(-1600, 1601)
        c = np.fft.irfft(np.fft.rfft(v, 131072) * np.fft.rfft(u, 131072).conj())
        k = int(l[abs(c[l]).argmax()])
        meta["corr"] = float(c[k] / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-15))
        if 0 <= k < 1600 and abs(meta["corr"]) > 0.2:
            lag = k
    meta.update(lag=lag, updates=np.round(np.mean(updates, 0) * 100, 2).tolist())
    signals["xmos"] = b[lag:]
    signals["ref"] = x
    result = {}
    for key, z in signals.items():
        assert np.isfinite(z).all()
        q = pcm(z)
        item = {}
        for name, (l, h) in windows.items():
            j = slice(l * F, h * F)
            y = z[j]
            s = signals["raw"][j]
            item[name] = dict(
                db=round(db(y), 2),
                zero=round(100 * float(np.mean(q[j] == 0)), 3),
                z16=round(100 * float(np.mean(pcm(y, 16) == 0)), 3),
                corr=round(
                    float(
                        np.dot(y, s) / (np.linalg.norm(s) * np.linalg.norm(y) + 1e-18)
                    ),
                    4,
                ),
                diff=round(db(s) - db(y - s), 2),
            )
        item["clip16"] = int(np.sum(abs(z * 16) >= 1))
        item["level"] = np.round(
            10
            * np.log10(
                np.mean(z[: (len(x) // F - 1) * F].reshape(-1, 800) ** 2, 1) + 1e-16
            ),
            1,
        ).tolist()
        result[key] = item
        print(key, [(v["db"], v["zero"], v["corr"]) for v in list(item.values())[:3]])
    print(meta)
    return dict(meta=meta, windows=windows, rows=result)


if __name__ == "__main__":
    Path(sys.argv[3]).write_text(
        json.dumps(analyze(Path(sys.argv[1]), sys.argv[2]), separators=(",", ":"))
    )
