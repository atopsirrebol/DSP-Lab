"""Offline Mandarin command dialogue on the upstream gate + PCM queue."""

import argparse, asyncio, ctypes as C, json, wave
from pathlib import Path
from duplex import Flex, EnergyVAD, vad_gated, np


def read(name):
    with wave.open("prompts/" + name + ".wav", "rb") as f:
        assert (f.getframerate(), f.getnchannels(), f.getsampwidth()) == (16000, 1, 2)
        return f.readframes(f.getnframes())


class Reader:
    def __init__(self):
        self.lib = lib = C.CDLL("./vosk/libvosk.so")
        ptr = C.c_void_p
        lib.vosk_set_log_level(-1)
        for fn, out, args in [
            ("model_new", ptr, [C.c_char_p]),
            ("recognizer_new", ptr, [ptr, C.c_float]),
            ("recognizer_accept_waveform", C.c_int, [ptr, C.c_char_p, C.c_int]),
            ("recognizer_final_result", C.c_char_p, [ptr]),
            ("recognizer_free", None, [ptr]),
        ]:
            f = getattr(lib, "vosk_" + fn)
            f.restype = out
            f.argtypes = args
        self.model = lib.vosk_model_new(b"vosk-model-small-cn-0.22")
        if not self.model:
            raise RuntimeError("missing model")

    def decode(self, data):
        r = self.lib.vosk_recognizer_new(self.model, 16000)
        if not r:
            raise RuntimeError("recognizer")
        try:
            if self.lib.vosk_recognizer_accept_waveform(r, data, len(data)) < 0:
                raise RuntimeError("decoder failed")
            return json.loads(self.lib.vosk_recognizer_final_result(r))["text"].replace(
                " ", ""
            )
        finally:
            self.lib.vosk_recognizer_free(r)


async def main(live, threshold):
    reader = Reader()
    io = Flex()
    tick = 0
    epoch = 0
    tasks = set()
    seen = []

    async def reply(data, turn):
        text = await asyncio.to_thread(reader.decode, data)
        if turn != epoch:
            return
        name = (
            "stop"
            if "停" in text
            else (
                "intro"
                if any(t in text for t in ["你好", "介绍", "麦克风", "再说"])
                else "retry"
            )
        )
        print(tick * 20, "ms", text, name, flush=True)
        seen.append(name)
        if name != "stop":
            io.arm_for_next_turn()
            await io.play(read(name))
            io.mark_playback_done()

    async def replay():
        for j, name in enumerate(["hello", "stop"]):
            if tasks:
                await asyncio.gather(*tasks)
            if j:
                assert io.is_playing
            payload = bytes(32000) + read(name) + bytes(32000)
            for i in range(0, len(payload) - 639, 640):
                io.render()
                yield payload[i : i + 640]
                await asyncio.sleep(0)

    async def chunks():
        nonlocal tick
        async for chunk in io.start_capture() if live else replay():
            tick += 1
            yield chunk

    interrupts = 0
    try:
        async for event, block in vad_gated(
            chunks(),
            EnergyVAD(threshold),
            chunk_ms=20,
            min_speech_ms=100,
            preroll_ms=400,
            silence_ms=600,
        ):
            if event == "speech_start":
                epoch += 1
                data = bytearray()
                if io.is_playing:
                    interrupts += 1
                    await io.stop_playback()
                    print(tick * 20, "ms BARGED_IN", flush=True)
            elif event == "audio":
                if len(data) < 16000 * 2 * 20:
                    data.extend(block)
            else:
                job = asyncio.create_task(reply(bytes(data), epoch))
                tasks.add(job)
                job.add_done_callback(tasks.discard)
        if tasks:
            await asyncio.gather(*tasks)
        if not live:
            assert (
                interrupts == 1 and seen == ["intro", "stop"] and not io.is_playing
            ), seen
    finally:
        await io.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--threshold", type=float, default=0.006)
    a = p.parse_args()
    asyncio.run(main(a.live, a.threshold))
