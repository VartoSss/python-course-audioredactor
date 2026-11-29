import wave
from math import sqrt
from pathlib import Path
from struct import iter_unpack, pack

import pytest

from audioredactor.audio import mp3_available, write_audio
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


def test_undo_restores_audio_and_fragment_order() -> None:
    timeline = Timeline()
    sound = tone()
    first = timeline.add("один", sound)
    second = timeline.add("два", tone(8000))
    timeline.change_volume(first.id, -6)
    assert rms(timeline.get(first.id).audio) < rms(sound)
    timeline.remove(first.id)
    assert tuple(timeline) == (second,)

    timeline.undo()
    assert [item.id for item in timeline] == [first.id, second.id]
    timeline.undo()
    assert timeline.get(first.id).audio.pcm == sound.pcm
    timeline.undo()
    timeline.undo()
    assert not timeline.can_undo
    assert tuple(timeline) == ()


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


@pytest.mark.parametrize("fade_in", [True, False])
def test_fade_changes_the_correct_end(fade_in: bool) -> None:
    timeline = Timeline()
    sound = tone()
    fragment = timeline.add("тон", sound)
    timeline.fade(fragment.id, 80, fade_in=fade_in)

    result = timeline.get(fragment.id).audio
    start, end = result.slice_ms(end=10), result.slice_ms(start=240)
    faded, untouched = (start, end) if fade_in else (end, start)
    assert rms(faded) < rms(sound) / 4
    assert rms(untouched) == rms(sound)
    assert result.duration_ms == sound.duration_ms


def test_crop_reverse_repeat_and_speed() -> None:
    timeline = Timeline()
    source = Audio.from_pcm(
        tone().pcm + tone(-12_000).pcm, channels=1, frame_rate=8_000, sample_width=2
    )
    fragment = timeline.add("тон", source)
    timeline.crop(fragment.id, 100, 300)
    timeline.reverse(fragment.id)
    result = timeline.get(fragment.id).audio
    negative = (-12_000).to_bytes(2, "little", signed=True)
    positive = (12_000).to_bytes(2, "little", signed=True)
    assert result.pcm == negative * 400 + positive * 1_200

    timeline.repeat(fragment.id, 3)
    assert timeline.get(fragment.id).duration_ms == 600
    timeline.change_speed(fragment.id, 2)
    assert timeline.get(fragment.id).duration_ms == 300


def test_stereo_reverse_preserves_channels_and_can_be_undone() -> None:
    timeline = Timeline()
    frames = [pack("<hh", 1, -10), pack("<hh", 2, -20), pack("<hh", 3, -30)]
    source = Audio.from_pcm(b"".join(frames), channels=2, frame_rate=1_000, sample_width=2)
    fragment = timeline.add("стерео", source)

    timeline.reverse(fragment.id)
    result = timeline.get(fragment.id).audio
    assert result.pcm == b"".join(reversed(frames))
    assert result.channels == source.channels
    assert result.duration_ms == source.duration_ms

    timeline.undo()
    assert timeline.get(fragment.id).audio.pcm == source.pcm


def test_failed_change_does_not_create_undo_step() -> None:
    timeline = Timeline()
    fragment = timeline.add("тон", tone())
    with pytest.raises(AudioEditError):
        timeline.crop(fragment.id, 200, 50)
    with pytest.raises(AudioEditError):
        timeline.fade(fragment.id, 251, fade_in=False)
    with pytest.raises(AudioEditError):
        timeline.remove(999)
    assert timeline.get(fragment.id) is fragment
    timeline.undo()
    assert not timeline.can_undo


def test_undo_restores_middle_fragment_after_split_and_remove() -> None:
    timeline = Timeline()
    first = timeline.add("один", tone())
    middle = timeline.add("два", tone(15000))
    last = timeline.add("три", tone())
    timeline.change_volume(middle.id, 20)
    edited = timeline.get(middle.id)
    timeline.split(middle.id, 120)
    right = tuple(timeline)[2]
    timeline.remove(right.id)

    timeline.undo()
    assert tuple(timeline)[2] is right
    timeline.undo()
    assert tuple(timeline) == (first, edited, last)
    timeline.undo()
    assert timeline.get(middle.id) is middle


def test_failed_effect_execution_does_not_create_undo_step() -> None:
    timeline = Timeline()
    fragment = timeline.add("короткий", tone().slice_ms(end=1))
    with pytest.raises(AudioEditError, match="пустой фрагмент"):
        timeline.change_speed(fragment.id, 4)
    assert timeline.get(fragment.id) is fragment
    timeline.undo()
    assert not timeline.can_undo


def test_history_is_bounded() -> None:
    timeline = Timeline()
    fragment = timeline.add("тон", tone())
    for _ in range(UNDO_LIMIT):
        timeline.reverse(fragment.id)
    for _ in range(UNDO_LIMIT):
        timeline.undo()
    assert tuple(timeline) == (fragment,)
    with pytest.raises(AudioEditError, match="отмены"):
        timeline.undo()


def test_export_joins_wav_in_timeline_order(tmp_path: Path) -> None:
    timeline = Timeline()
    first, second = tone(), tone(-8_000, rate=16_000, channels=2)
    source = tmp_path / "один.WAV"
    write_audio(source, (first,))
    timeline.add_file(source)
    timeline.add("два", second)
    destination = tmp_path / "результат.wav"
    timeline.export(destination)

    with wave.open(str(destination), "rb") as output:
        assert (output.getframerate(), output.getnchannels(), output.getsampwidth()) == (16_000, 2, 2)
        frames = output.readframes(output.getnframes())
    assert frames.endswith(second.pcm)
    prefix = frames[:-len(second.pcm)]
    assert abs(len(prefix) // 4 - 4000) <= 1
    assert all(sample == 12_000 for (sample,) in iter_unpack("<h", prefix))


def test_failed_export_keeps_existing_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(self: Path, target: Path) -> None:
        raise OSError("test")

    timeline = Timeline()
    timeline.add("тон", tone())
    destination = tmp_path / "existing.wav"
    destination.write_bytes(b"original")
    monkeypatch.setattr(Path, "replace", fail)

    with pytest.raises(AudioEditError, match="сохранить"):
        timeline.export(destination)
    assert destination.read_bytes() == b"original"
    assert list(tmp_path.iterdir()) == [destination]


def test_invalid_inputs(tmp_path: Path) -> None:
    timeline = Timeline()
    with pytest.raises(AudioEditError, match="хотя бы один"):
        timeline.export(tmp_path / "empty.wav")
    with pytest.raises(AudioEditError, match="расширением"):
        timeline.add_file(tmp_path / "notes.txt")
    with pytest.raises(AudioEditError, match="прочитать"):
        timeline.add_file(tmp_path / "missing.wav")
    with pytest.raises(AudioEditError, match="нет звука"):
        timeline.add("пустой", tone().slice_ms(end=0))
    assert not timeline.can_undo


@pytest.mark.skipif(not mp3_available(), reason="FFmpeg недоступен")
def test_mp3_round_trip(tmp_path: Path) -> None:
    timeline = Timeline()
    timeline.add("тон", tone())
    destination = tmp_path / "результат.mp3"
    timeline.export(destination)
    result = Timeline().add_file(destination)
    assert abs(result.duration_ms - 250) <= 150
    assert rms(result.audio) > 1000
