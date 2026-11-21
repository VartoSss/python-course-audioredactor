from dataclasses import dataclass

from ...audio import Fragment
from ._fragment_operations import replace_audio
from ._restore_fragment import _RestoreFragment


@dataclass(slots=True)
class ReverseCommand(_RestoreFragment):
    def execute(self, fragments: dict[int, Fragment]) -> None:
        replace_audio(fragments, self.fragment, self.fragment.audio.reverse())
