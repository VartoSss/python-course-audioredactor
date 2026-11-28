import tkinter as tk
from collections.abc import Callable, Iterable
from tkinter import ttk

from ..core import Audio, Playback, Timeline
from ..errors import AudioEditError


class PlaybackPanel(ttk.LabelFrame):
    def __init__(
        self,
        parent: tk.Misc,
        *,
        timeline: Timeline,
        selected_id: Callable[[], int | None],
        on_error: Callable[[AudioEditError], None],
    ) -> None:
        super().__init__(parent, text="Воспроизведение", padding=8)
        self._timeline = timeline
        self._selected_id = selected_id
        self._on_error = on_error
        self._playback = Playback()
        self._poll_job: str | None = None

        self._fragment_button = ttk.Button(
            self, text="Выбранный фрагмент", command=self._play_fragment
        )
        self._fragment_button.pack(side="left")
        self._timeline_button = ttk.Button(self, text="Весь таймлайн", command=self._play_timeline)
        self._timeline_button.pack(side="left", padx=8)
        self._stop_button = ttk.Button(self, text="Стоп", command=self.stop, state="disabled")
        self._stop_button.pack(side="left")
        self._status = tk.StringVar(self)
        ttk.Label(self, textvariable=self._status).pack(side="left", padx=8)

    def set_controls(self, *, has_selection: bool, has_fragments: bool) -> None:
        self._fragment_button.configure(state="normal" if has_selection else "disabled")
        self._timeline_button.configure(state="normal" if has_fragments else "disabled")

    def _play_fragment(self) -> None:
        selected = self._selected_id()
        if selected is not None:
            self._play((self._timeline.get(selected).audio,), "Звучит фрагмент")

    def _play_timeline(self) -> None:
        self._play(self._timeline.audio_segments(), "Звучит таймлайн")

    def _play(self, audio: Iterable[Audio], status: str) -> None:
        self._cancel_poll()
        try:
            self._playback.play(audio)
        except AudioEditError as error:
            self._set_status("")
            self._on_error(error)
        else:
            self._set_status(status)
            self._poll_job = self.after(100, self._poll)

    def _poll(self) -> None:
        self._poll_job = None
        try:
            playing = self._playback.poll()
        except AudioEditError as error:
            self._set_status("")
            self._on_error(error)
            return
        if playing:
            self._poll_job = self.after(100, self._poll)
        else:
            self._set_status("")

    def _cancel_poll(self) -> None:
        if self._poll_job is not None:
            self.after_cancel(self._poll_job)
            self._poll_job = None

    def stop(self) -> None:
        self._cancel_poll()
        try:
            self._playback.stop()
        except AudioEditError as error:
            self._set_status("")
            self._on_error(error)
        else:
            self._set_status("")

    def _set_status(self, message: str) -> None:
        self._status.set(message)
        self._stop_button.configure(state="normal" if self._playback.active else "disabled")
