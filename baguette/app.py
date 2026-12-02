import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from textual.app import App

from .audio import Audio
from .lessons import discover_lessons
from .progress import Progress


def in_kitty() -> bool:
    return bool(os.environ.get("KITTY_WINDOW_ID")) or os.environ.get("TERM") == "xterm-kitty"


class Baguette(App[None]):
    TITLE = "Baguette"
    CSS_PATH = "baguette.tcss"

    def __init__(self, root: Path, *, audio: Audio | None = None, kitty: bool | None = None) -> None:
        super().__init__()
        self.entries, self.errors = discover_lessons(root / "lessons")
        self.progress = Progress(root / "data.json")
        try:
            self.completed = self.progress.read()
        except (OSError, ValueError) as error:
            self.completed = set()
            self.errors.append(f"Nie można odczytać data.json: {error}")
        self.audio = audio if audio is not None else Audio(root / ".baguette")
        self.audio_executor = ThreadPoolExecutor(max_workers=1)
        self.kitty = in_kitty() if kitty is None else kitty

    def on_mount(self) -> None:
        from .screens.menu import MenuScreen

        self.push_screen(MenuScreen())

    def on_unmount(self) -> None:
        self.audio_executor.shutdown(wait=False, cancel_futures=True)
