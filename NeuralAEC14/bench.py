"""Export levels only; only complete fixed-array recordings are accepted."""

from pathlib import Path
import sys, subprocess, tempfile, json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "NeuralAEC13"))
from session13 import F, H, load, locate, Engine, Beam, db, np, sf


def aec3(exe, x, v):
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in"
        dst = src.with_name("out")
        np.pad(np.stack([x, v], 1), ((0, 640 - len(x) % 640), (0, 0))).astype(
            "<f8"
        ).tofile(src)
        subprocess.run(
            [exe, src, dst, *sys.argv[4:]], check=True, stdout=subprocess.DEVNULL
        )
        y = np.fromfile(dst, "<f8")[128 : 128 + len(x)]
        assert len(y) == len(x) and np.isfinite(y).all()
        return y


def process(folder, exe):
    folder = Path(folder)
    a, sr = sf.read(folder / "six.wav")
    x, hz = sf.read(folder / "play.wav")
    if (
        sr != F
        or hz != F
        or a.ndim != 2
        or a.shape[1] != 6
        or x.ndim != 1
        or np.max(abs(a)) >= 0.9999
    ):
        raise ValueError("need 16 kHz mono reference and unclipped six-channel capture")
    starts = [int(locate(v, 0)[0]) for v in a[:, 2:].T]
    assert np.ptp(starts) <= 7
    if len(a) != 34 * F:
        raise ValueError("complete recordings only")
    x, m, b, _ = load(folder)
    n = min(len(m), len(x)) // H * H
    x = x[:n]
    m = m[:n]
    a3 = np.stack([aec3(exe, x, v) for v in m.T], 1)
    eng = Engine()
    scaled = Engine()
    beam = Beam()
    raw = Beam()
    res = []
    for i in range(0, n, H):
        j = slice(i, i + H)
        e, z, y, r = eng.push(x[j], m[j])
        extra = scaled.push(x[j] * 32, m[j])[2]
        res.append(
            np.stack(
                [extra, raw.push(m[j], r["angle"]), y, beam.push(a3[j], r["angle"])]
            )
        )
    signals = np.concatenate(res, 1)
    # Estimate board lag on the quiet interval only.
    u = m[13 * F : 17 * F, 0]
    v = b[13 * F : 17 * F]
    c = np.fft.irfft(np.fft.rfft(v, 131072) * np.fft.rfft(u, 131072).conj())
    lags = np.arange(-1600, 1601)
    k = int(lags[abs(c[lags]).argmax()])
    corr = float(c[k] / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-15))
    print("board", k, corr)
    if abs(k) >= 1600 or abs(corr) < 0.25 or k < 0:
        k = 0  # shared USB clock only
    end = min(n - 4, len(b) - k) // 320 * 320
    sig = dict(
        scaled=signals[0, 4 : 4 + end],
        raw=signals[1, 4 : 4 + end],
        neural=signals[2, 4 : 4 + end],
        aec3=signals[3, 4 : 4 + end],
        xmos=b[k : k + end],
        mic=m[:end, 0],
        ref=x[:end],
    )
    rows = {}
    # Private working files, never checked into git.
    private = folder / "derived"
    private.mkdir(exist_ok=True)

    for key, s in sig.items():
        sf.write(private / (key + ".wav"), s, F, subtype="FLOAT")
        far = db(s[4 * F : 11 * F])
        gap = db(s[13 * F : 17 * F])
        rows[key] = dict(
            far=round(far, 2),
            gap=round(gap, 2),
            second=round(db(s[19 * F : 27 * F]), 2),
            levels=np.round(
                10 * np.log10(np.mean(s.reshape(-1, 320) ** 2, 1) + 1e-16), 1
            ).tolist(),
        )
        print(key, far, gap, far - gap)
    print("active", np.mean(np.mean(x.reshape(-1, H) ** 2, 1) > 2e-6))
    return dict(
        active=round(float(np.mean(np.mean(x.reshape(-1, H) ** 2, 1) > 2e-6)), 5),
        full=True,
        seconds=len(a) / F,
        peaks=starts,
        lag=k,
        corr=round(corr, 3),
        rows=rows,
    )


if __name__ == "__main__":
    result = process(*sys.argv[1:3])
    Path(sys.argv[3]).write_text(json.dumps(result, separators=(",", ":")))
