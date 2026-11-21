from dataclasses import dataclass

from ...audio import Fragment


@dataclass(slots=True)
class AddCommand:
    fragment: Fragment

    def execute(self, fragments: dict[int, Fragment]) -> None:
        fragments[self.fragment.id] = self.fragment

    def undo(self, fragments: dict[int, Fragment]) -> None:
        del fragments[self.fragment.id]
