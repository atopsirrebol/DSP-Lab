"""One private ALSA session, four raw inputs plus two DSP slots. Stop playback on a confirmed near burst."""

import ctypes as c, sys, wave, math, json, time, threading
from array import array
from pathlib import Path

F = 16000
if sys.argv[1:] != ["--record"]:
    raise SystemExit("explicit --record required")
with wave.open("plan.wav") as f:
    assert (f.getnchannels(), f.getframerate(), f.getsampwidth()) == (1, F, 2)
    x = array("h", f.readframes(f.getnframes()))
if len(x) != 50 * F or max(map(abs, x)) > 63 or Path("events.json").exists():
    raise SystemExit("wrong plan or old session")
lib = c.CDLL("libasound.so.2")


def check(n):
    if n < 0:
        raise RuntimeError("ALSA " + str(n))
    return n


def device(kind, ch):
    h = c.c_void_p()
    check(lib.snd_pcm_open(c.byref(h), b"hw:L16K6Ch,0", kind, 0))
    check(lib.snd_pcm_set_params(h, 2, 3, ch, F, 0, 80000))
    return h


rec = device(1, 6)
play = device(0, 2)
N = len(x)
out = c.create_string_buffer(N * 12)
sent = 0
mute = 0
events = []
cuts = []
errors = []
done = False


def writer():
    global sent, done
    try:
        while sent < N:
            v = 0 if sent < mute else 1
            block = x[sent : sent + 160]
            if not v:
                if not cuts or cuts[-1][0] != mute:
                    cuts.append((mute, sent))
                block = array("h", [0]) * 160
                x[sent : sent + 160] = block
            buf = c.create_string_buffer(
                b"".join(i.to_bytes(2, "little", signed=True) * 2 for i in block)
            )
            j = 0
            while j < 160:
                j += check(lib.snd_pcm_writei(play, c.byref(buf, j * 4), 160 - j))
            sent += 160
        check(lib.snd_pcm_drain(play))
        done = True
    except Exception as e:
        errors.append(str(e))


def save(name, ch, data):
    with wave.open(name, "wb") as f:
        f.setparams((ch, 2, F, 0, "NONE", ""))
        f.writeframes(data)


with open("events.json", "x") as log:
    n = 0
    level = []
    hits = 0
    check(lib.snd_pcm_start(rec))
    t0 = time.monotonic()
    print("START", flush=True)
    thread = threading.Thread(target=writer, daemon=True)
    thread.start()
    try:
        while n < N:
            j = 0
            while j < 160:
                j += check(lib.snd_pcm_readi(rec, c.byref(out, (n + j) * 12), 160 - j))
            m = memoryview(out).cast("B")[n * 12 : (n + 160) * 12].cast("h")
            rms = math.sqrt(sum(m[i] ** 2 for i in range(2, 960, 6)) / 160)
            n += 160
            if 3 * F <= n <= 10 * F:
                level.append(rms)
            if n == 10 * F:
                threshold = max(5, sorted(level)[int(0.95 * len(level))] * 2)
            if (
                any((t + 0.29) * F < n < (t + 2.8) * F for t in [36, 44])
                and sent >= mute
            ):
                hits = hits + 1 if rms > threshold else 0
                if hits >= 6:
                    mute = (39 if n < 40 * F else 47) * F
                    events.append(
                        dict(
                            first=n - 960,
                            decision=n,
                            queued=sent,
                            elapsed=time.monotonic() - t0,
                        )
                    )
                    hits = 0
            else:
                hits = 0
            if errors:
                raise RuntimeError(errors)
        thread.join(2)
    finally:
        ok = done and n == N
        save("six.wav" if ok else "partial.wav", 6, out.raw[: n * 12])
        save("play.wav", 1, x.tobytes())
        info = dict(
            cuts=cuts,
            ok=ok,
            frames=n,
            events=events,
            threshold=locals().get("threshold"),
            errors=errors,
        )
        print(info)
        json.dump(info, log)
    if not ok:
        raise RuntimeError("incomplete")
