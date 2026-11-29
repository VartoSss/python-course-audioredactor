from collections.abc import Iterator
from itertools import count
from pathlib import Path

from ..audio import Audio, load_audio, write_audio
from ..audio import Fragment as Fragment
from .commands import (
    AddCommand,
    ChangeSpeedCommand,
    ChangeVolumeCommand,
    Command,
    CropCommand,
    FadeInCommand,
    FadeOutCommand,
    RemoveCommand,
    RepeatCommand,
    ReverseCommand,
    SplitCommand,
)
from ..errors import AudioEditError


UNDO_LIMIT = 30


class Timeline:
    def __init__(self) -> None:
        self._fragments: dict[int, Fragment] = {}
        self._history: list[Command] = []
        self._ids = count(1)

    def __iter__(self) -> Iterator[Fragment]:
        yield from self._fragments.values()

    def __len__(self) -> int:
        return len(self._fragments)

    @property
    def can_undo(self) -> bool:
        return bool(self._history)

    def get(self, fragment_id: int) -> Fragment:
        try:
            return self._fragments[fragment_id]
        except KeyError as error:
            raise AudioEditError("Выбранный фрагмент отсутствует на таймлайне.") from error

    def _execute(self, command: Command) -> None:
        command.execute(self._fragments)
        self._history.append(command)
        if len(self._history) > UNDO_LIMIT:
            del self._history[0]

    def add_file(self, path: Path) -> Fragment:
        return self.add(path.stem, load_audio(path))

    def add(self, name: str, audio: Audio) -> Fragment:
        if audio.duration_ms == 0:
            raise AudioEditError("В файле нет звука длительностью хотя бы 1 мс.")
        if audio.channels not in (1, 2):
            raise AudioEditError("Поддерживаются моно- и стереофайлы.")
        fragment = Fragment(next(self._ids), name, audio)
        self._execute(AddCommand(fragment))
        return fragment

    def remove(self, fragment_id: int) -> None:
        self._execute(RemoveCommand(self.get(fragment_id)))

    def undo(self) -> None:
        if not self._history:
            raise AudioEditError("Нет изменений для отмены.")
        self._history[-1].undo(self._fragments)
        self._history.pop()

    def change_volume(self, fragment_id: int, db: float) -> None:
        self._execute(ChangeVolumeCommand(self.get(fragment_id), db))

    def fade(self, fragment_id: int, duration_ms: int, *, fade_in: bool) -> None:
        command = FadeInCommand if fade_in else FadeOutCommand
        self._execute(command(self.get(fragment_id), duration_ms))

    def crop(self, fragment_id: int, start_ms: int, end_ms: int) -> None:
        self._execute(CropCommand(self.get(fragment_id), start_ms, end_ms))

    def reverse(self, fragment_id: int) -> None:
        self._execute(ReverseCommand(self.get(fragment_id)))

    def split(self, fragment_id: int, at_ms: int) -> None:
        self._execute(SplitCommand(self.get(fragment_id), at_ms, self._ids))

    def repeat(self, fragment_id: int, times: int) -> None:
        self._execute(RepeatCommand(self.get(fragment_id), times))

    def change_speed(self, fragment_id: int, multiplier: float) -> None:
        self._execute(ChangeSpeedCommand(self.get(fragment_id), multiplier))

    def audio_segments(self) -> Iterator[Audio]:
        for fragment in self:
            yield fragment.audio

    def export(self, path: Path) -> None:
        write_audio(path, self.audio_segments())
