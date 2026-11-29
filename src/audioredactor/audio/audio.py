from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory

from pydub import AudioSegment
from pydub.exceptions import CouldntDecodeError, CouldntEncodeError

from ..errors import AudioEditError


SUPPORTED_FORMATS = {".wav", ".mp3"}


@dataclass(frozen=True, slots=True)
class Audio:
    """Аудиоданные редактора. Преобразования возвращают новый объект."""

    _segment: AudioSegment

    @classmethod
    def from_pcm(
        cls, data: bytes, *, channels: int, frame_rate: int, sample_width: int
    ) -> "Audio":
        return cls(AudioSegment(
            data=data, channels=channels, frame_rate=frame_rate, sample_width=sample_width
        ))

    @property
    def duration_ms(self) -> int:
        return len(self._segment)

    @property
    def channels(self) -> int:
        channels: int = self._segment.channels
        return channels

    @property
    def pcm(self) -> bytes:
        data: bytes = self._segment.raw_data
        return data

    def change_volume(self, db: float) -> "Audio":
        return Audio(self._segment.apply_gain(db))

    def fade_in(self, duration_ms: int) -> "Audio":
        return Audio(self._segment.fade_in(duration_ms))

    def fade_out(self, duration_ms: int) -> "Audio":
        return Audio(self._segment.fade_out(duration_ms))

    def slice_ms(self, start: int = 0, end: int | None = None) -> "Audio":
        return Audio(self._segment[start:end])

    def reverse(self) -> "Audio":
        if self.channels == 1:
            return Audio(self._segment.reverse())
        channels = self._segment.split_to_mono()
        return Audio(AudioSegment.from_mono_audiosegments(*(channel.reverse() for channel in channels)))

    def repeat(self, times: int) -> "Audio":
        return Audio(self._segment * times)

    def change_speed(self, multiplier: float) -> "Audio":
        frame_rate = self._segment.frame_rate
        shifted = Audio.from_pcm(
            self.pcm, channels=self.channels,
            frame_rate=round(frame_rate * multiplier), sample_width=self._segment.sample_width,
        )
        return Audio(shifted._segment.set_frame_rate(frame_rate))


def mp3_available() -> bool:
    return which(AudioSegment.converter) is not None


def _audio_format(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_FORMATS:
        raise AudioEditError("Выберите файл с расширением .wav или .mp3.")
    if suffix == ".mp3" and not mp3_available():
        raise AudioEditError("Для работы с MP3 установите FFmpeg и добавьте его в PATH.")
    return suffix[1:]


def load_audio(path: Path) -> Audio:
    fmt = _audio_format(path)
    try:
        with path.open("rb") as source:
            audio: AudioSegment = AudioSegment.from_file(
                source, format=fmt, codec="mp3" if fmt == "mp3" else None
            )
    except (OSError, CouldntDecodeError, ValueError) as error:
        raise AudioEditError(f"Не удалось прочитать «{path.name}». Проверьте файл.") from error
    return Audio(audio)


def _join(fragments: Iterable[Audio]) -> AudioSegment:
    segments = tuple(audio._segment for audio in fragments)
    if not segments:
        raise AudioEditError("Добавьте хотя бы один фрагмент на таймлайн.")

    frame_rate = max(segment.frame_rate for segment in segments)
    channels = max(segment.channels for segment in segments)
    sample_width = max(segment.sample_width for segment in segments)
    data = b"".join(
        segment.set_channels(channels).set_frame_rate(frame_rate)
        .set_sample_width(sample_width).raw_data
        for segment in segments
    )
    return AudioSegment(
        data=data, sample_width=sample_width, frame_rate=frame_rate, channels=channels
    )


def write_preview(path: Path, fragments: Iterable[Audio]) -> float:
    audio = _join(fragments).set_frame_rate(44_100).set_sample_width(2)
    with path.open("w+b") as output:
        audio.export(output, format="wav")
    seconds: float = audio.frame_count() / audio.frame_rate
    return seconds


def write_audio(path: Path, fragments: Iterable[Audio]) -> None:
    if path.suffix.lower() != ".wav":
        raise AudioEditError("Для экспорта выберите файл WAV.")
    combined = _join(fragments)
    try:
        with TemporaryDirectory(dir=path.parent, prefix=".audio-export-") as directory:
            temporary = Path(directory) / path.name
            with temporary.open("w+b") as output:
                combined.export(output, format="wav")
            temporary.replace(path)
    except (OSError, CouldntEncodeError, ValueError) as error:
        raise AudioEditError(
            f"Не удалось сохранить «{path.name}». Проверьте путь и доступное место."
        ) from error
