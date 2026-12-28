"""Replay real output PCM at original gain through upstream EnergyVAD."""

import asyncio, wave, json
from ovs_agent.vad import EnergyVAD
from ovs_agent.audio.vad_gate import vad_gated


async def run(file, threshold, ms):
    with wave.open(file, "rb") as f:
        assert (
            f.getframerate() == 16000
            and f.getnchannels() == 1
            and f.getsampwidth() == 2
        )
        events = []
        for start, end in [(4, 11), (19, 27)]:
            f.setpos(start * 16000)

            async def frames():
                for i in range(50 * (end - start)):
                    yield f.readframes(320)

            async for event, _ in vad_gated(
                frames(),
                EnergyVAD(threshold),
                chunk_ms=20,
                min_speech_ms=ms,
                silence_ms=600,
            ):
                if event == "speech_start":
                    events.append(round(f.tell() / 16000, 2))
        return events


async def main():
    table = {}
    for case in ["speech", "quiet"]:
        for method in ["neural", "aec3", "xmos"]:
            key = case + "-" + method
            table[key] = {
                str(t): await run(key + ".wav", t, 180)
                for t in [0.012, 0.006, 0.002, 0.001]
            }
    print(json.dumps(table))


if __name__ == "__main__":
    asyncio.run(main())
