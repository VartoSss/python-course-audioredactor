from collections.abc import Iterator
from itertools import count
from pathlib import Path

from ..audio import Audio, load_audio
from ..audio import Fragment as Fragment
from ..errors import AudioEditError




class Timeline:
    def __init__(self) -> None:
        self._fragments: dict[int, Fragment] = {}
        self._ids = count(1)

    def __iter__(self) -> Iterator[Fragment]:
        yield from self._fragments.values()

    def __len__(self) -> int:
        return len(self._fragments)

    def get(self, fragment_id: int) -> Fragment:
        try:
            return self._fragments[fragment_id]
        except KeyError as error:
            raise AudioEditError("Выбранный фрагмент отсутствует на таймлайне.") from error

    def add_file(self, path: Path) -> Fragment:
        return self.add(path.stem, load_audio(path))

    def add(self, name: str, audio: Audio) -> Fragment:
        if audio.duration_ms == 0:
            raise AudioEditError("В файле нет звука длительностью хотя бы 1 мс.")
        if audio.channels not in (1, 2):
            raise AudioEditError("Поддерживаются моно- и стереофайлы.")
        fragment = Fragment(next(self._ids), name, audio)
        self._fragments[fragment.id] = fragment
        return fragment

    def remove(self, fragment_id: int) -> None:
        del self._fragments[self.get(fragment_id).id]
