import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from audioredactor.core import Audio, playback
from audioredactor.errors import AudioEditError


@pytest.mark.parametrize(
    ("platform", "program", "arguments"),
    [
        ("darwin", "afplay", []),
        ("linux", "ffplay", ["-nodisp", "-autoexit", "-loglevel", "error"]),
    ],
)
def test_playback_prepares_wav_and_cleans_up(
    platform: str, program: str, arguments: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    process = Mock()
    process.poll.return_value = None
    start_process = Mock(return_value=process)
    audio = Audio.from_pcm(b"\x00\x10" * 800, channels=1, frame_rate=8000, sample_width=2)
    player = playback.Playback()

    with monkeypatch.context() as patch:
        patch.setattr(playback, "sys", SimpleNamespace(platform=platform))
        patch.setattr(playback, "which", lambda name: name if name == program else None)
        patch.setattr(playback, "Popen", start_process)
        player.play((audio,))
        command = start_process.call_args.args[0]
        preview = Path(command[-1])
        assert command[:-1] == [program, *arguments]
        with wave.open(str(preview), "rb") as wav:
            assert wav.getframerate() == 44_100
            assert wav.getsampwidth() == 2
            assert wav.readframes(1) == b"\x00\x10"
        assert player.poll()

        process.poll.return_value = 0
        assert not player.poll()
        assert not preview.parent.exists()

        process.poll.return_value = None
        player.play((audio,))
        preview = Path(start_process.call_args.args[0][-1])
        player.stop()
        process.kill.assert_called_once()
        assert not player.active
        assert not preview.parent.exists()


def test_missing_player_cleans_up(monkeypatch: pytest.MonkeyPatch) -> None:
    player = playback.Playback()
    audio = Audio.from_pcm(b"\x00\x00" * 800, channels=1, frame_rate=8000, sample_width=2)
    with monkeypatch.context() as patch:
        patch.setattr(playback, "sys", SimpleNamespace(platform="linux"))
        patch.setattr(playback, "which", lambda _: None)
        with pytest.raises(AudioEditError, match="ffplay"):
            player.play((audio,))
    assert not player.active
