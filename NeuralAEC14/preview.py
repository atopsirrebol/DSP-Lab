"""One second fade-in/out playback only. No third party Python modules."""

import ctypes as c, sys

lib = c.CDLL("libasound.so.2")


def check(n):
    if n < 0:
        lib.snd_strerror.restype = c.c_char_p
        raise RuntimeError(lib.snd_strerror(n))
    return n


def device(kind, ch):
    h = c.c_void_p()
    check(lib.snd_pcm_open(c.byref(h), b"hw:L16K6Ch,0", kind, 0))
    check(lib.snd_pcm_set_params(h, 2, 3, ch, 16000, 0, 120000))
    return h


if sys.argv[1:] != ["--preview"]:
    sys.exit("use --preview")
import math, array

play = device(0, 2)
tone = array.array("h")
for i in range(16000):
    amp = 64 * math.sin(math.pi * i / 16000) ** 2
    tone.extend([int(amp * math.sin(2 * math.pi * 440 * i / 16000))] * 2)
buf = c.create_string_buffer(tone.tobytes())
i = 0
while i < 16000:
    i += check(lib.snd_pcm_writei(play, c.byref(buf, 4 * i), 16000 - i))
check(lib.snd_pcm_drain(play))
