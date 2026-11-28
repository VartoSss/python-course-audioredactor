import tkinter as tk
from collections.abc import Callable, Iterable
from tkinter import ttk

from ..core import Fragment


class TimelinePanel(ttk.LabelFrame):
    def __init__(self, parent: tk.Misc, on_select: Callable[[], None]) -> None:
        super().__init__(parent, text="Таймлайн", padding=8)
        self._tracks = ttk.Treeview(
            self, columns=("name", "duration"), show="headings", selectmode="browse"
        )
        self._tracks.heading("name", text="Фрагмент")
        self._tracks.heading("duration", text="Длина, с")
        self._tracks.column("name", width=410)
        self._tracks.column("duration", width=92, anchor="e", stretch=False)
        scrollbar = ttk.Scrollbar(self, command=self._tracks.yview)
        self._tracks.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self._tracks.pack(fill="both", expand=True)
        self._tracks.bind("<<TreeviewSelect>>", lambda _: on_select())

    @property
    def selected_id(self) -> int | None:
        rows = self._tracks.selection()
        return int(rows[0]) if rows else None

    def render(self, fragments: Iterable[Fragment], selected: int | None) -> None:
        self._tracks.delete(*self._tracks.get_children())
        for fragment in fragments:
            self._tracks.insert(
                "", "end", iid=str(fragment.id),
                values=(fragment.name, f"{fragment.duration_ms / 1000:.3f}"),
            )
        if selected is not None and self._tracks.exists(str(selected)):
            self._tracks.selection_set(str(selected))
            self._tracks.see(str(selected))
