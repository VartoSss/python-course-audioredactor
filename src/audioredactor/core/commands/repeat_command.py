from dataclasses import dataclass

from ...errors import AudioEditError
from ...audio import Fragment
from ._fragment_operations import replace_audio
from ._restore_fragment import _RestoreFragment


@dataclass(slots=True)
class RepeatCommand(_RestoreFragment):
    times: int

    def execute(self, fragments: dict[int, Fragment]) -> None:
        if not 2 <= self.times <= 20:
            raise AudioEditError("Допустимое число повторов — от 2 до 20.")
        replace_audio(fragments, self.fragment, self.fragment.audio.repeat(self.times))
