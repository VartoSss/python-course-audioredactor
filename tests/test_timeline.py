import wave
from math import sqrt
from pathlib import Path
from struct import iter_unpack, pack

import pytest

from audioredactor.core import Audio, Timeline
from audioredactor.core.timeline import UNDO_LIMIT
from audioredactor.errors import AudioEditError


def tone(sample: int = 12_000, *, rate: int = 8_000, channels: int = 1) -> Audio:
    return Audio.from_pcm(
        data=sample.to_bytes(2, "little", signed=True) * (rate // 4 * channels),
        channels=channels, frame_rate=rate, sample_width=2,
    )


def rms(audio: Audio) -> float:
    samples = [sample for (sample,) in iter_unpack("<h", audio.pcm)]
    return sqrt(sum(sample ** 2 for sample in samples) / len(samples))


def test_remove_and_undo() -> None:
    timeline = Timeline()
    fragment = timeline.add("тон", tone())
    timeline.remove(fragment.id)
    assert tuple(timeline) == ()
    timeline.undo()
    assert tuple(timeline) == (fragment,)
