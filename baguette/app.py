from .course_app import CourseApp
from .course_app import in_kitty as in_kitty
from .screens.menu import MenuScreen


class Baguette(CourseApp):
    TITLE = "Baguette"
    CSS_PATH = "baguette.tcss"

    def on_mount(self) -> None:
        self.push_screen(MenuScreen())
