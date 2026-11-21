from dataclasses import dataclass
from math import isfinite

from ...errors import AudioEditError
from ...audio import Fragment
from ._fragment_operations import replace_audio
from ._restore_fragment import _RestoreFragment


@dataclass(slots=True)
class ChangeSpeedCommand(_RestoreFragment):
    multiplier: float

    def execute(self, fragments: dict[int, Fragment]) -> None:
        if not isfinite(self.multiplier) or not 0.25 <= self.multiplier <= 4:
            raise AudioEditError("Допустимый множитель скорости — от 0,25 до 4.")
        audio = self.fragment.audio.change_speed(self.multiplier)
        replace_audio(fragments, self.fragment, audio)
