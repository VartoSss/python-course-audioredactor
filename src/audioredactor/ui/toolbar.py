import tkinter as tk
from collections.abc import Callable
from tkinter import ttk


class Toolbar(ttk.Frame):
    def __init__(
        self,
        parent: tk.Misc,
        *,
        on_add: Callable[[], None],
        on_undo: Callable[[], None],
        on_export: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        ttk.Button(self, text="Добавить аудио…", command=on_add).pack(side="left")
        self._undo_button = ttk.Button(self, text="Отменить", command=on_undo)
        self._undo_button.pack(side="left", padx=8)
        self._export_button = ttk.Button(self, text="Экспорт…", command=on_export)
        self._export_button.pack(side="right")

    def set_controls(self, *, can_undo: bool, has_fragments: bool) -> None:
        self._undo_button.configure(state="normal" if can_undo else "disabled")
        self._export_button.configure(state="normal" if has_fragments else "disabled")
