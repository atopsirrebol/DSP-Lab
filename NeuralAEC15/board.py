"""Time 16 ms frames of a note 14 hardware capture. No access to audio devices."""

from safe15 import *
import wave, time, json


def read(file, c):
    with wave.open(str(file), "rb") as f:
        assert f.getnchannels() == c and f.getframerate() == F and f.getsampwidth() == 2
        return (
            np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, c) / 32768.0
        )


p = Path(sys.argv[1])
x = read(p / "play.wav", 1)[:, 0]
m = read(p / "six.wav", 6)[:, 2:]
assert len(x) == 32 * F and len(m) == 34 * F
w = x[F : F + 6400]
n = 65536
score = np.fft.irfft(np.fft.rfft(m[: 3 * F, 0], n) * np.fft.rfft(w, n).conj())
k = int(abs(score[: 3 * F - len(w)]).argmax()) - F - 128
assert 0 < k < 2 * F
times = []
for run in range(3):
    model = Safe()
    blocks = []
    for i in range(0, len(x), H):
        start = time.perf_counter_ns()
        out = pcm(model.push(x[i : i + H], m[i + k : i + k + H])[3], 16)
        times.append((time.perf_counter_ns() - start) * 1e-6)
        blocks.append(out)
    y = np.concatenate(blocks)[4 + 4 * F : 4 + 11 * F]
print(
    json.dumps(
        dict(
            blocks=len(times),
            ms=np.percentile(times, [50, 95, 99, 100]).round(3).tolist(),
            over16=int(np.sum(np.array(times) > 16)),
            zero=round(100 * float(np.mean(y == 0)), 3),
        )
    )
)
