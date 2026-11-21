from typing import Protocol

from ...audio import Fragment


class Command(Protocol):
    def execute(self, fragments: dict[int, Fragment]) -> None: ...

    def undo(self, fragments: dict[int, Fragment]) -> None: ...
