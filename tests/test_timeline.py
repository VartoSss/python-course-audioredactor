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


def test_split_inserts_next_to_original_and_can_be_undone() -> None:
    timeline = Timeline()
    first = timeline.add("один", tone())
    second = timeline.add("два", tone())
    timeline.split(first.id, 110)

    left, right, last = tuple(timeline)
    assert (left.id, last.id) == (first.id, second.id)
    assert (left.duration_ms, right.duration_ms) == (110, 140)
    assert left.audio.pcm + right.audio.pcm == first.audio.pcm
    timeline.undo()
    assert tuple(timeline) == (first, second)


def test_remove_and_undo() -> None:
    timeline = Timeline()
    fragment = timeline.add("тон", tone())
    timeline.remove(fragment.id)
    assert tuple(timeline) == ()
    timeline.undo()
    assert tuple(timeline) == (fragment,)
