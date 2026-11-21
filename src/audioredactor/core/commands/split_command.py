from collections.abc import Iterator
from dataclasses import dataclass, field, replace

from ...errors import AudioEditError
from ...audio import Fragment
from ._fragment_operations import index_of, insert_at


@dataclass(slots=True)
class SplitCommand:
    fragment: Fragment
    at_ms: int
    ids: Iterator[int]
    _right_id: int = field(init=False)

    def execute(self, fragments: dict[int, Fragment]) -> None:
        if not 0 < self.at_ms < self.fragment.duration_ms:
            raise AudioEditError("Точка разреза должна быть строго внутри фрагмента.")
        left_audio = self.fragment.audio.slice_ms(end=self.at_ms)
        right_audio = self.fragment.audio.slice_ms(start=self.at_ms)
        self._right_id = next(self.ids)
        left = replace(self.fragment, audio=left_audio)
        right = replace(
            self.fragment, id=self._right_id,
            name=f"{self.fragment.name} (часть 2)", audio=right_audio,
        )
        index = index_of(fragments, self.fragment.id)
        fragments[left.id] = left
        insert_at(fragments, index + 1, right)

    def undo(self, fragments: dict[int, Fragment]) -> None:
        del fragments[self._right_id]
        fragments[self.fragment.id] = self.fragment
