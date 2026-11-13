from dataclasses import dataclass

from .audio import Audio


@dataclass(frozen=True, slots=True)
class Fragment:
    id: int
    name: str
    audio: Audio

    @property
    def duration_ms(self) -> int:
        return self.audio.duration_ms
