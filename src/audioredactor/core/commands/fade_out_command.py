from dataclasses import dataclass

from ...audio import Fragment
from ._fragment_operations import replace_audio, validate_fade
from ._restore_fragment import _RestoreFragment


@dataclass(slots=True)
class FadeOutCommand(_RestoreFragment):
    duration_ms: int

    def execute(self, fragments: dict[int, Fragment]) -> None:
        validate_fade(self.duration_ms, self.fragment)
        replace_audio(fragments, self.fragment, self.fragment.audio.fade_out(self.duration_ms))
