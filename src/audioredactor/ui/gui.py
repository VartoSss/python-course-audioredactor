import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..core import Timeline
from ..errors import AudioEditError
from .effects_panel import EffectsPanel
from .playback_panel import PlaybackPanel
from .timeline_panel import TimelinePanel
from .toolbar import Toolbar


class GraphicalInterface:
    def __init__(self, window: tk.Tk) -> None:
        self.window = window
        self.timeline = Timeline()
        self.window.title("AudioRedactor")

        panel = ttk.Frame(window, padding=16)
        panel.pack(fill="both", expand=True)

        self._toolbar = Toolbar(
            panel, on_add=self._add, on_undo=self._undo, on_export=self._export
        )
        self._toolbar.pack(fill="x", pady=(0, 12))

        self._timeline_panel = TimelinePanel(panel, on_select=self._update_buttons)
        self._timeline_panel.pack(fill="both", expand=True)

        self._effects_panel = EffectsPanel(
            panel,
            timeline=self.timeline,
            selected_id=lambda: self._timeline_panel.selected_id,
            on_action=self._perform,
        )
        self._effects_panel.pack(fill="x", pady=12)

        self._playback_panel = PlaybackPanel(
            panel,
            timeline=self.timeline,
            selected_id=lambda: self._timeline_panel.selected_id,
            on_error=self._show_error,
        )
        self._playback_panel.pack(fill="x", pady=(0, 12))
        window.protocol("WM_DELETE_WINDOW", self._close)

        self.status = tk.StringVar(window, "Добавьте файл WAV или MP3.")
        ttk.Label(panel, textvariable=self.status).pack(anchor="w")
        window.bind("<Control-z>", lambda _: self._undo() if self.timeline.can_undo else None)
        self._update_buttons()
        window.update_idletasks()
        window.minsize(panel.winfo_reqwidth(), panel.winfo_reqheight())

    def _update_buttons(self) -> None:
        has_fragments = bool(len(self.timeline))
        has_selection = self._timeline_panel.selected_id is not None
        self._toolbar.set_controls(can_undo=self.timeline.can_undo, has_fragments=has_fragments)
        self._effects_panel.set_enabled(has_selection)
        self._playback_panel.set_controls(has_selection=has_selection, has_fragments=has_fragments)

    def _refresh(self, selected: int | None) -> None:
        self._timeline_panel.render(self.timeline, selected)
        self.status.set(f"Фрагментов на таймлайне — {len(self.timeline)}")
        self._update_buttons()

    def _perform(self, action: Callable[[], None], selected: int | None) -> None:
        try:
            action()
        except AudioEditError as error:
            self._show_error(error)
        else:
            self._refresh(selected)

    def _show_error(self, error: AudioEditError) -> None:
        messagebox.showerror("Ошибка редактирования", str(error), parent=self.window)

    def _add(self) -> None:
        path = filedialog.askopenfilename(
            parent=self.window, title="Добавить аудиофрагмент",
            filetypes=[("Аудио WAV и MP3", ("*.wav", "*.mp3"))],
        )
        if path:
            try:
                fragment = self.timeline.add_file(Path(path))
            except AudioEditError as error:
                self._show_error(error)
            else:
                self._refresh(fragment.id)

    def _export(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self.window, title="Экспорт таймлайна", defaultextension=".wav",
            filetypes=[("WAV", "*.wav"), ("MP3", "*.mp3")],
        )
        if path:
            try:
                self.timeline.export(Path(path))
            except AudioEditError as error:
                self._show_error(error)
            else:
                self.status.set(f"Сохранено в «{Path(path).name}»")

    def _close(self) -> None:
        self._playback_panel.stop()
        self.window.destroy()

    def _undo(self) -> None:
        self._perform(self.timeline.undo, self._timeline_panel.selected_id)


def main() -> None:
    window = tk.Tk()
    GraphicalInterface(window)
    window.mainloop()
