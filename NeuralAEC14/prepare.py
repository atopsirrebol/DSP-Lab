from bench import F, np, sf, sys, Path

if Path("play.wav").exists():
    raise SystemExit("use a fresh directory")
from session13 import marker

v, sr = sf.read("voice.wav")
v = np.interp(np.arange(0, len(v), sr / F), np.arange(len(v)), v)
print(len(v) / F)
v = np.tanh(v / 0.1)
x = np.zeros(32 * F)
x[2 * F : 12 * F] = v[: 10 * F]
x[18 * F : 29 * F] = np.resize(v[10 * F :], 11 * F)
for t in (2, 18):
    x[t * F : t * F + 320] *= np.linspace(0, 1, 320)
for t in (12, 29):
    x[t * F - 320 : t * F] *= np.linspace(1, 0, 320)
for t in (1, 30):
    x[t * F : t * F + 6400] = marker(t == 30) / 0.18
if "--noise" in sys.argv:
    from session13 import scene

    x = np.tanh(scene()[0] / 0.022)
    for t in (1, 30):
        x[t * F : t * F + 6400] = marker(t == 30) / 0.18
sf.write("play.wav", np.rint(63 * x).astype("int16"), F)
