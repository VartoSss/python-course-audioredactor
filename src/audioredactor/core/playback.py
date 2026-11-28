import sys
from collections.abc import Iterable
from pathlib import Path
from shutil import which
from subprocess import DEVNULL, Popen
from tempfile import TemporaryDirectory
from time import monotonic

from ..audio import Audio, write_preview
from ..errors import AudioEditError

if sys.platform == "win32":
    import winsound


class Playback:
    def __init__(self) -> None:
        self._directory: TemporaryDirectory[str] | None = None
        self._process: Popen[bytes] | None = None
        self._ends_at = 0.0

    @property
    def active(self) -> bool:
        return self._directory is not None

    def play(self, audio: Iterable[Audio]) -> None:
        self.stop()
        try:
            self._directory = TemporaryDirectory(prefix="audioredactor-play-")
            path = Path(self._directory.name) / "preview.wav"
            duration = write_preview(path, audio)
            if sys.platform == "win32":
                winsound.PlaySound(
                    str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
                )
                self._ends_at = monotonic() + duration + 0.1
            else:
                self._process = Popen(
                    self._player_command(path), stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL
                )
        except (OSError, RuntimeError) as error:
            self.stop()
            raise AudioEditError("Не удалось запустить воспроизведение.") from error
        except AudioEditError:
            self.stop()
            raise

    def _player_command(self, path: Path) -> list[str]:
        if sys.platform == "darwin" and (afplay := which("afplay")):
            return [afplay, str(path)]
        if ffplay := which("ffplay"):
            return [ffplay, "-nodisp", "-autoexit", "-loglevel", "error", str(path)]
        raise AudioEditError("Для воспроизведения установите ffplay и добавьте его в PATH.")

    def poll(self) -> bool:
        if not self.active:
            return False
        if self._process is not None:
            code = self._process.poll()
            if code is None:
                return True
            self.stop()
            if code != 0:
                raise AudioEditError("Проигрыватель завершился с ошибкой. Проверьте вывод звука.")
        elif monotonic() < self._ends_at:
            return True
        else:
            self.stop()
        return False

    def stop(self) -> None:
        if self._directory is None:
            return
        try:
            if self._process is not None:
                if self._process.poll() is None:
                    self._process.kill()
                self._process.wait()
            elif sys.platform == "win32" and self._ends_at:
                winsound.PlaySound(None, 0)
        except (OSError, RuntimeError) as error:
            raise AudioEditError("Не удалось остановить воспроизведение.") from error
        finally:
            self._process = None
            self._ends_at = 0.0
            directory, self._directory = self._directory, None
            try:
                directory.cleanup()
            except OSError as error:
                raise AudioEditError("Не удалось удалить временный файл воспроизведения.") from error
