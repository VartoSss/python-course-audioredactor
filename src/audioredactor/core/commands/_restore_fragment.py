from dataclasses import dataclass

from ...audio import Fragment


@dataclass(slots=True)
class _RestoreFragment:
    fragment: Fragment

    def undo(self, fragments: dict[int, Fragment]) -> None:
        fragments[self.fragment.id] = self.fragment
