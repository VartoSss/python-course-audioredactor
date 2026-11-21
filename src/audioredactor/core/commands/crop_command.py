from dataclasses import dataclass

from ...errors import AudioEditError
from ...audio import Fragment
from ._fragment_operations import replace_audio
from ._restore_fragment import _RestoreFragment


@dataclass(slots=True)
class CropCommand(_RestoreFragment):
    start_ms: int
    end_ms: int

    def execute(self, fragments: dict[int, Fragment]) -> None:
        if not 0 <= self.start_ms < self.end_ms <= self.fragment.duration_ms:
            raise AudioEditError("Укажите начало и конец внутри фрагмента в порядке возрастания.")
        end = None if self.end_ms == self.fragment.duration_ms else self.end_ms
        replace_audio(fragments, self.fragment, self.fragment.audio.slice_ms(self.start_ms, end))
