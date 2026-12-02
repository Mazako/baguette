import argparse
import os
from pathlib import Path

from .app import Baguette, in_kitty
from .audio import prepare_audio


def main() -> None:
    cli = argparse.ArgumentParser(prog="baguette", description="Kurs francuskiego od zera do A1")
    cli.add_argument("command", nargs="?", choices=("setup-audio",), help="pobierz modele i przygotuj głosy")
    args = cli.parse_args()
    root = Path(__file__).resolve().parent.parent
    if args.command == "setup-audio":
        try:
            prepare_audio(root / ".baguette")
        except ImportError as error:
            cli.exit(1, f"Brak zależności audio: {error}. Uruchom uv sync --extra audio.\n")
    else:
        if in_kitty():
            from textual_image._terminal import get_cell_size

            get_cell_size()
            os.environ.pop("NO_COLOR", None)
        Baguette(root).run()


if __name__ == "__main__":
    main()
