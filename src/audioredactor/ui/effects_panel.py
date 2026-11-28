import tkinter as tk
from collections.abc import Callable
from math import isfinite
from tkinter import simpledialog, ttk

from ..core import Timeline
from ..errors import AudioEditError


class EffectsPanel(ttk.LabelFrame):
    def __init__(
        self,
        parent: tk.Misc,
        *,
        timeline: Timeline,
        selected_id: Callable[[], int | None],
        on_action: Callable[[Callable[[], None], int], None],
    ) -> None:
        super().__init__(parent, text="Действия с выбранным фрагментом", padding=8)
        self._timeline = timeline
        self._selected_id = selected_id
        self._on_action = on_action
        actions: tuple[tuple[str, Callable[[int], None]], ...] = (
            ("Громкость", self._volume),
            ("Fade in", lambda fragment_id: self._fade(fragment_id, fade_in=True)),
            ("Fade out", lambda fragment_id: self._fade(fragment_id, fade_in=False)),
            ("Обрезать", self._crop),
            ("Разрезать", self._split),
            ("Развернуть", self._timeline.reverse),
            ("Скорость", self._speed),
            ("Повторить", self._repeat),
            ("Удалить", self._timeline.remove),
        )
        self._buttons: list[ttk.Button] = []
        for index, (label, action) in enumerate(actions):
            button = ttk.Button(self, text=label, command=self._bind_effect(action))
            button.grid(row=index // 3, column=index % 3, sticky="ew", padx=3, pady=3)
            self._buttons.append(button)
        for column in range(3):
            self.columnconfigure(column, weight=1)

    def set_enabled(self, enabled: bool) -> None:
        for button in self._buttons:
            button.configure(state="normal" if enabled else "disabled")

    def _bind_effect(self, action: Callable[[int], None]) -> Callable[[], None]:
        def apply() -> None:
            selected = self._selected_id()
            if selected is not None:
                self._on_action(lambda: action(selected), selected)

        return apply

    def _ask_number(self, title: str, prompt: str) -> float | None:
        value = simpledialog.askstring(title, prompt, parent=self.winfo_toplevel())
        if value is None:
            return None
        try:
            number = float(value.strip().replace(",", "."))
        except ValueError as error:
            raise AudioEditError("Введите число.") from error
        if not isfinite(number):
            raise AudioEditError("Введите конечное число.")
        return number

    def _ask_time(self, fragment_id: int, title: str, prompt: str) -> int | None:
        duration = self._timeline.get(fragment_id).duration_ms
        value = self._ask_number(title, f"{prompt}\nДлина фрагмента — {duration / 1000:.3f} с.")
        if value is None:
            return None
        if not 0 <= value <= duration / 1000:
            raise AudioEditError("Укажите время в пределах фрагмента.")
        return round(value * 1000)

    def _volume(self, fragment_id: int) -> None:
        value = self._ask_number("Громкость", "Изменение в дБ. Для уменьшения введите число со знаком минус.")
        if value is not None:
            self._timeline.change_volume(fragment_id, value)

    def _fade(self, fragment_id: int, *, fade_in: bool) -> None:
        title = "Fade in" if fade_in else "Fade out"
        duration = self._ask_time(fragment_id, title, "Длительность эффекта в секундах.")
        if duration is not None:
            self._timeline.fade(fragment_id, duration, fade_in=fade_in)

    def _crop(self, fragment_id: int) -> None:
        start = self._ask_time(fragment_id, "Обрезка", "Начало сохраняемого участка в секундах.")
        if start is not None:
            end = self._ask_time(fragment_id, "Обрезка", "Конец сохраняемого участка в секундах.")
            if end is not None:
                self._timeline.crop(fragment_id, start, end)

    def _split(self, fragment_id: int) -> None:
        at = self._ask_time(fragment_id, "Разрез", "Позиция разреза в секундах.")
        if at is not None:
            self._timeline.split(fragment_id, at)

    def _speed(self, fragment_id: int) -> None:
        value = self._ask_number("Скорость", "Множитель скорости от 0,25 до 4.")
        if value is not None:
            self._timeline.change_speed(fragment_id, value)

    def _repeat(self, fragment_id: int) -> None:
        times = simpledialog.askinteger(
            "Повтор", "Сколько раз должен звучать фрагмент?", parent=self.winfo_toplevel(),
            minvalue=2, maxvalue=20,
        )
        if times is not None:
            self._timeline.repeat(fragment_id, times)
