"""OpenVoiceStream e0f41da / Flex ALSA adapter. Default: no device or network."""

import argparse, asyncio, ctypes as C, threading
import numpy as np
from ovs_agent.audio_io import AudioIO
from ovs_agent.audio.vad_gate import vad_gated
from ovs_agent.vad import EnergyVAD


class Flex(AudioIO):
    def __init__(self):
        super().__init__(
            input_sr=16000,
            output_sr=16000,
            chunk_ms=20,
            mic_channels=6,
            mic_channel_select=0,
        )
        self.halt = threading.Event()
        self.thread = None

    def _ensure_output(self):
        # AudioIO.play fills the official queue, drained by the ALSA worker.
        self._ensure_playback_buffer()

    def render(self):
        data = bytearray(640)
        self._output_callback(data, 320, None, None)
        mono = np.frombuffer(data, "<i2").astype(float)
        return np.repeat(np.rint(mono * 63 / 32768).astype("<i2"), 2).tobytes()

    async def start_capture(self):
        loop = asyncio.get_running_loop()
        q = asyncio.Queue(10)

        def deliver(item):
            if q.full():
                self.halt.set()
                while not q.empty():
                    q.get_nowait()
                item = RuntimeError("audio queue overrun")
            q.put_nowait(item)

        self.thread = threading.Thread(
            target=self.worker,
            args=(lambda v: loop.call_soon_threadsafe(deliver, v),),
            daemon=True,
        )
        self.thread.start()
        try:
            while True:
                value = await asyncio.wait_for(q.get(), 2)
                if isinstance(value, Exception):
                    raise value
                yield value
        finally:
            self.halt.set()

    def worker(self, send):
        lib = C.CDLL("libasound.so.2")
        handles = []

        def check(n):
            if n < 0:
                raise OSError(-n, "ALSA Flex")
            return n

        def open_pcm(direction, channels):
            h = C.c_void_p()
            check(lib.snd_pcm_open(C.byref(h), b"hw:L16K6Ch,0", direction, 0))
            handles.append(h)
            check(lib.snd_pcm_set_params(h, 2, 3, channels, 16000, 0, 80000))
            return h

        def transfer(fn, h, buf, width):
            i = 0
            while i < 320:
                i += check(fn(h, C.byref(buf, width * i), 320 - i))

        try:
            mic = open_pcm(1, 6)
            speaker = open_pcm(0, 2)
            block = C.create_string_buffer(3840)
            check(lib.snd_pcm_start(mic))
            while not self.halt.is_set():
                transfer(lib.snd_pcm_readi, mic, block, 12)
                send(np.frombuffer(block.raw, "<i2")[::6].tobytes())
                transfer(
                    lib.snd_pcm_writei,
                    speaker,
                    C.create_string_buffer(self.render()),
                    4,
                )
        except Exception as exc:
            send(exc)
        finally:
            for h in handles:
                lib.snd_pcm_drop(h)
                lib.snd_pcm_close(h)

    async def close(self):
        self.halt.set()
        if self.thread:
            await asyncio.to_thread(self.thread.join, 2)
        await super().close()


async def selftest():
    # Real upstream PCM buffer and VAD; no sound card, ASR or LLM.
    io = Flex()
    block = np.full(320, 12000, dtype="<i2").tobytes()
    silence = bytes(640)
    await io.play(block * 100)
    events = []
    i = 0

    async def source():
        nonlocal i
        for i in range(100):
            frame = io.render()
            if i < 39:
                assert any(frame)
            else:
                assert not any(frame)
            yield block if 30 <= i < 55 else silence

    kept = []
    async for event, payload in vad_gated(
        source(),
        EnergyVAD(0.012),
        chunk_ms=20,
        preroll_ms=400,
        min_speech_ms=180,
        silence_ms=600,
    ):
        if event == "audio":
            kept.append(payload)
            continue
        events.append((event, (i + 1) * 20))
        if event == "speech_start":
            assert io.is_playing
            await io.stop_playback()
            await io.play(block)  # stale TTS packet
    assert events == [("speech_start", 780), ("speech_end", 1700)], events
    assert kept.count(block) == 25
    io.arm_for_next_turn()
    await io.play(block)
    assert any(io.render())
    await io.close()
    print(events, "25/25 input blocks retained, stale audio muted, next turn OK")


async def live():
    from ovs_agent import Config
    from ovs_agent.apps.multi_mode.app import MultiModeApp

    config = Config(
        client_vad_backend="energy",
        client_vad_threshold=0.012,
        client_vad_speech_min_ms=180,
        client_vad_silence_ms=600,
        client_vad_drive_eos=True,
        barge_in_enabled=True,
        barge_in_min_speaking_ms=500,
        mic_drop_while_speaking=False,
    )
    config.slv_config["vad"] = "none"
    app = MultiModeApp(config)
    app.audio = Flex()
    try:
        await app.run()
    finally:
        await app.audio.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live-local", action="store_true")
    asyncio.run(live() if parser.parse_args().live_local else selftest())
