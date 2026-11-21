from dataclasses import replace

from ...audio import Audio, Fragment
from ...errors import AudioEditError


def index_of(fragments: dict[int, Fragment], fragment_id: int) -> int:
    for index, key in enumerate(fragments):
        if key == fragment_id:
            return index
    raise AudioEditError("Выбранный фрагмент отсутствует на таймлайне.")


def insert_at(fragments: dict[int, Fragment], index: int, fragment: Fragment) -> None:
    order = list(fragments.values())
    order.insert(index, fragment)
    fragments.clear()
    fragments.update((item.id, item) for item in order)


def validate_fade(duration_ms: int, fragment: Fragment) -> None:
    if not 0 < duration_ms <= fragment.duration_ms:
        raise AudioEditError("Длительность затухания или нарастания должна помещаться во фрагмент.")


def replace_audio(fragments: dict[int, Fragment], fragment: Fragment, audio: Audio) -> None:
    if audio.duration_ms == 0:
        raise AudioEditError("Операция оставляет пустой фрагмент.")
    fragments[fragment.id] = replace(fragment, audio=audio)
