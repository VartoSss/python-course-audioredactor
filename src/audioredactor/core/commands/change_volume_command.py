from dataclasses import dataclass
from math import isfinite

from ...errors import AudioEditError
from ...audio import Fragment
from ._fragment_operations import replace_audio
from ._restore_fragment import _RestoreFragment


@dataclass(slots=True)
class ChangeVolumeCommand(_RestoreFragment):
    db: float

    def execute(self, fragments: dict[int, Fragment]) -> None:
        if not isfinite(self.db) or not -60 <= self.db <= 30:
            raise AudioEditError("Изменение громкости должно быть от −60 до +30 дБ.")
        replace_audio(fragments, self.fragment, self.fragment.audio.change_volume(self.db))
