from dataclasses import dataclass, field

from ...audio import Fragment
from ._fragment_operations import index_of, insert_at


@dataclass(slots=True)
class RemoveCommand:
    fragment: Fragment
    _index: int = field(init=False)

    def execute(self, fragments: dict[int, Fragment]) -> None:
        self._index = index_of(fragments, self.fragment.id)
        del fragments[self.fragment.id]

    def undo(self, fragments: dict[int, Fragment]) -> None:
        insert_at(fragments, self._index, self.fragment)
