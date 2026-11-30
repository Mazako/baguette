from math import sin

from rich.text import Text
from textual.widget import Widget


LETTERS = {
    "B": ("███ ", "█  █", "███ ", "█  █", "███ "),
    "A": (" ██ ", "█  █", "████", "█  █", "█  █"),
    "G": (" ███", "█   ", "█ ██", "█  █", " ███"),
    "U": ("█  █", "█  █", "█  █", "█  █", " ██ "),
    "E": ("████", "█   ", "███ ", "█   ", "████"),
    "T": ("████", " ██ ", " ██ ", " ██ ", " ██ "),
}
LOGO = tuple(" ".join(LETTERS[c][row] for c in "BAGUETTE") for row in range(5))
STRIPES = ("#658de8", "#f8f2e2", "#f27274")


class CourseBanner(Widget):
    def on_mount(self) -> None:
        self.phase = 0
        self.set_interval(0.16, self.wave)

    def wave(self) -> None:
        if self.screen.is_current:
            self.phase = (self.phase + 1) % 32
            self.refresh()

    def render(self) -> Text:
        compact = self.size.width < 58
        logo = ("", "", "B A G U E T T E", "", "") if compact else LOGO
        width = 9 if compact else 15
        result = Text(no_wrap=True)
        for row, letters in enumerate(logo):
            result.append(letters.ljust(len(logo[2])) + "   ", style="#f4c987")
            result.append("┃", style="#b39876")
            for col in range(width):
                bend = sin(col * 0.45 - self.phase * 0.19635) * col / width
                top = round(2 + 2 * bend)
                upper = top <= 2 * row < top + 6
                lower = top <= 2 * row + 1 < top + 6
                result.append((" ", "▄", "▀", "█")[2 * upper + lower], style=STRIPES[3 * col // width])
            if row < 4:
                result.append("\n")
        return result
