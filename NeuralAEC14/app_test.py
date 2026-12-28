"""Test the pinned agent's actual interrupt transition. Only SLV transport mocked."""

import asyncio
from unittest.mock import AsyncMock
from ovs_agent import Config
from ovs_agent.apps.multi_mode.app import MultiModeApp
from ovs_agent.state import ConvState
from duplex import Flex, EnergyVAD
from local14 import read


async def test():
    cfg = Config(
        client_vad_backend="energy",
        client_vad_threshold=0.006,
        client_vad_speech_min_ms=100,
        barge_in_enabled=True,
        barge_in_min_speaking_ms=500,
        mic_drop_while_speaking=False,
    )
    app = MultiModeApp(cfg)
    app.audio = Flex()
    app.slv = AsyncMock()
    app._client_vad = EnergyVAD(0.006)
    app._set_state(ConvState.SPEAKING)
    await app.audio.play(read("intro"))
    await asyncio.sleep(0.52)
    pcm = read("stop")
    for i in range(0, len(pcm) - 639, 640):
        await app._update_vad(pcm[i : i + 640], 20)
        if app._state == ConvState.BARGED_IN:
            break
    app.slv.abort.assert_awaited_once_with(keep_asr=True)
    print(app._state, app.slv.mock_calls, app.audio.is_playing)
    assert app._state == ConvState.BARGED_IN and not app.audio.is_playing
    await app.audio.play(read("intro"))
    assert not any(app.audio.render())
    await app.audio.close()


if __name__ == "__main__":
    asyncio.run(test())
