from .course_app import CourseApp, in_kitty
from .screens.menu import MenuScreen

__all__ = ["Baguette", "in_kitty"]


class Baguette(CourseApp):
    TITLE = "Baguette"
    CSS_PATH = "baguette.tcss"

    def on_mount(self) -> None:
        self.push_screen(MenuScreen())
