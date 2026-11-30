import asyncio
from collections.abc import Callable
from hashlib import sha256
from itertools import groupby
from threading import Event

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Input, ListItem, ListView, Static

from .answers import matches_answer
from .audio import Clip
from .lessons import CourseEntry, Flashcard, Listening, Note, Pronunciation, Slide, Translation
from .slides import SlideView


class LessonItem(ListItem):
    def __init__(self, entry: CourseEntry, completed: bool) -> None:
        self.entry = entry
        self.title_label = Static(markup=False)
        super().__init__(self.title_label)
        self.refresh_status(completed)

    def refresh_status(self, completed: bool) -> None:
        mark = "✓" if completed else "○"
        self.title_label.update(f"{mark}  {self.entry.lesson.title}")


class MenuScreen(Screen):
    BINDINGS = [Binding("q", "app.quit", "Wyjdź")]

    def compose(self) -> ComposeResult:
        yield Static("BAGUETTE", id="wordmark")
        yield Static("Francuski od zera do A1", id="subtitle")
        entries = self.app.entries
        if entries:
            items = []
            for module, group in groupby(entries, key=lambda entry: entry.module):
                items.append(ListItem(Static(module, classes="module-label", markup=False), disabled=True))
                items.extend(LessonItem(entry, entry.lesson.id in self.app.completed) for entry in group)
            yield ListView(*items, id="lessons")
        else:
            yield Static(
                "Brak zapisanych lekcji. Zatwierdzone lekcje z katalogu lessons/ pojawią się tutaj.",
                id="empty",
            )
        if self.app.errors:
            with VerticalScroll(id="menu-errors"):
                for error in self.app.errors:
                    yield Static(error, classes="error", markup=False)
        yield Footer()

    @on(ListView.Selected)
    def open_lesson(self, event: ListView.Selected) -> None:
        if isinstance(event.item, LessonItem):
            self.app.push_screen(LessonScreen(event.item.entry))

    def on_screen_resume(self) -> None:
        for item in self.query(LessonItem):
            item.refresh_status(item.entry.lesson.id in self.app.completed)


class LessonScreen(Screen):
    BINDINGS = [
        Binding("escape", "leave", "Menu"),
        Binding("left", "previous", "Wstecz"),
        Binding("right", "next", "Dalej"),
        Binding("up", "move_choice(-1)", show=False, priority=True),
        Binding("down", "move_choice(1)", "Wybierz odpowiedź", key_display="↑↓", priority=True),
    ]

    def __init__(self, entry: CourseEntry) -> None:
        super().__init__()
        self.entry = entry
        self.index = 0
        self.passed: set[str] = set()
        self.flipped: set[str] = set()
        self.heard: set[str] = set()
        self.feedback: dict[str, tuple[str, bool]] = {}
        self.clip: Clip | None = None
        self.stop_audio = Event()
        self.busy = False
        self.recording = False

    @property
    def slide(self) -> Slide:
        return self.entry.lesson.slides[self.index]

    def compose(self) -> ComposeResult:
        yield Static(self.entry.lesson.title, id="lesson-title", markup=False)
        yield Static(self.entry.lesson.objectivePl, id="objective", markup=False)
        yield Static(id="position")
        with VerticalScroll(id="slide-content"):
            yield self.slide_view()
        yield Static(id="feedback", markup=False)
        with Horizontal(id="navigation"):
            yield Button("Wstecz", id="back")
            yield Button("Dalej", variant="success", id="next")
        yield Footer()

    def slide_view(self) -> SlideView:
        return SlideView(
            self.entry, self.slide, kitty=self.app.kitty,
            flipped=self.slide.id in self.flipped, heard=self.slide.id in self.heard,
        )

    def on_mount(self) -> None:
        self.refresh_slide_controls()
        self.focus_slide()

    def refresh_slide_controls(self) -> None:
        slide = self.slide
        count = len(self.entry.lesson.slides)
        self.query_one("#position", Static).update(f"SLAJD {self.index + 1} / {count}")
        self.query_one("#back", Button).disabled = self.index == 0
        next_button = self.query_one("#next", Button)
        next_button.label = "Zakończ lekcję" if self.index + 1 == count else "Dalej"
        next_button.disabled = self.busy or self.recording or not self.can_advance()
        message, error = self.feedback.get(slide.id, ("", False))
        feedback = self.query_one("#feedback", Static)
        feedback.update(message)
        feedback.set_class(error, "error")
        for button in self.query(SlideView).first().query(Button):
            if button.id == "replay":
                button.disabled = self.clip is None or self.busy or self.recording
            elif button.id == "record":
                button.label = "Zakończ nagranie" if self.recording else "Nagraj próbę"
                button.disabled = self.busy
            elif button.id == "listen":
                button.disabled = self.busy or self.recording
            elif isinstance(slide, Listening):
                button.disabled = self.busy or slide.id not in self.heard
        for field in self.query(Input):
            field.disabled = self.busy or (isinstance(slide, Listening) and slide.id not in self.heard)

    def focus_slide(self) -> None:
        for selector in ("#answer", "#flip", "#listen", "#next"):
            widgets = self.query(selector)
            if widgets and not widgets.first().disabled:
                widgets.first().focus()
                break

    def can_advance(self) -> bool:
        if isinstance(self.slide, Note):
            return True
        if isinstance(self.slide, Flashcard):
            return self.slide.id in self.flipped
        return self.slide.id in self.passed

    async def redraw_slide(self) -> None:
        content = self.query_one("#slide-content", VerticalScroll)
        await content.remove_children()
        await content.mount(self.slide_view())
        content.scroll_home(animate=False)
        self.refresh_slide_controls()
        self.focus_slide()

    def stop_recording_or_audio(self) -> None:
        self.stop_audio.set()
        self.busy = False
        if self.recording:
            self.recording = False
            self.app.audio.cancel_recording()

    def action_leave(self) -> None:
        self.stop_recording_or_audio()
        self.dismiss()

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action == "move_choice":
            slide = self.slide
            return bool(isinstance(slide, Listening) and slide.choices and slide.id in self.heard and not self.busy)
        return super().check_action(action, parameters)

    def action_move_choice(self, direction: int) -> None:
        choices = list(self.query("Button.answer-choice"))
        focused = self.focused
        if focused in choices:
            index = max(0, min(choices.index(focused) + direction, len(choices) - 1))
        else:
            index = 0 if direction > 0 else len(choices) - 1
        choices[index].focus()

    async def action_previous(self) -> None:
        if self.index:
            await self.move_to(self.index - 1)

    async def action_next(self) -> None:
        if self.busy or self.recording or not self.can_advance():
            return
        if self.index + 1 < len(self.entry.lesson.slides):
            await self.move_to(self.index + 1)
            return
        try:
            self.app.progress.complete(self.entry.lesson.id)
        except (OSError, ValueError) as error:
            self.show_feedback(f"Błąd zapisu postępu: {error}. Spróbuj ponownie.", error=True)
        else:
            self.app.completed.add(self.entry.lesson.id)
            self.app.notify("Lekcja ukończona.")
            self.dismiss()

    async def move_to(self, index: int) -> None:
        self.stop_recording_or_audio()
        self.index = index
        self.clip = None
        await self.redraw_slide()

    def show_feedback(self, text: str, *, error: bool = False) -> None:
        self.feedback[self.slide.id] = text, error
        self.refresh_slide_controls()

    def submit(self, value: str) -> None:
        slide = self.slide
        if self.busy or self.recording:
            return
        if isinstance(slide, Translation):
            correct = matches_answer(value, slide.answersFr)
        elif isinstance(slide, Listening) and slide.id in self.heard:
            correct = matches_answer(value, slide.answers or []) if slide.mode == "extract" else value == slide.correctChoiceId
        else:
            return
        explanation = f" {slide.explanationPl}" if slide.explanationPl else ""
        if correct:
            self.passed.add(slide.id)
            self.show_feedback("Dobrze." + explanation)
            self.query_one("#next", Button).focus()
        else:
            self.passed.discard(slide.id)
            self.show_feedback("Spróbuj ponownie." + explanation, error=True)

    @on(Input.Submitted, "#answer")
    def submit_input(self, event: Input.Submitted) -> None:
        self.submit(event.value)

    @on(Button.Pressed)
    async def handle_button(self, event: Button.Pressed) -> None:
        name = event.button.id or ""
        match name:
            case "next":
                await self.action_next()
            case "back":
                await self.action_previous()
            case "flip":
                self.flipped.add(self.slide.id)
                view = self.query_one(SlideView)
                view.flipped = not view.flipped
                await view.recompose()
                self.refresh_slide_controls()
                self.focus_slide()
            case "check":
                self.submit(self.query_one("#answer", Input).value)
            case "listen":
                self.listen()
            case "record":
                self.record()
            case "replay":
                if self.clip is not None:
                    clip = self.clip
                    self.do_audio("Odtwarzanie nagrania…", lambda stop: self.app.audio.play(clip, stop))
            case choice if choice.startswith("choice-"):
                if isinstance(self.slide, Listening) and self.slide.choices:
                    index = int(choice.removeprefix("choice-"))
                    self.submit(self.slide.choices[index].id)

    def listen(self) -> None:
        slide = self.slide
        if isinstance(slide, Listening):
            if slide.utterances:
                lines = [(line.role, line.textFr) for line in slide.utterances]
            else:
                lines = [("narrator", slide.textFr)]
        elif isinstance(slide, Pronunciation):
            lines = [("narrator", slide.targetFr)]
        else:
            return
        audio = self.app.audio
        voice_offset = sha256(f"{self.entry.lesson.id}/{slide.id}".encode()).digest()[0]
        self.do_audio(
            "Przygotowanie i odtwarzanie…",
            lambda stop: audio.speak(lines, stop, voice_offset=voice_offset),
            kind="listen",
        )

    def record(self) -> None:
        slide = self.slide
        if not isinstance(slide, Pronunciation) or self.busy:
            return
        try:
            if not self.recording:
                self.app.audio.start_recording()
                self.clip = None
                self.recording = True
                self.show_feedback("Nagrywanie… Wybierz „Zakończ nagranie”.")
                return
            self.recording = False
            self.clip = clip = self.app.audio.stop_recording()
        except Exception as error:
            self.show_feedback(f"Błąd mikrofonu: {error}", error=True)
            return
        audio = self.app.audio
        self.do_audio(
            "Rozpoznawanie wypowiedzi…",
            lambda stop: "" if stop.is_set() else audio.recognize(clip, bool(slide.acceptedIpa)),
            kind="recognize",
        )

    def do_audio(self, message: str, work: Callable, *, kind: str = "") -> None:
        if self.busy or self.recording:
            return
        slide = self.slide
        stop = self.stop_audio = Event()
        self.busy = True
        self.show_feedback(message)

        async def run() -> None:
            try:
                result = await asyncio.get_running_loop().run_in_executor(self.app.audio_executor, work, stop)
            except Exception as error:
                if not stop.is_set():
                    self.busy = False
                    self.show_feedback(f"Błąd audio: {error}", error=True)
                return
            if stop.is_set():
                return
            self.busy = False
            if kind == "listen" and isinstance(slide, Listening):
                self.heard.add(slide.id)
                self.show_feedback("")
                if slide.id not in self.passed:
                    self.query_one("#answer" if slide.mode == "extract" else "#choice-0").focus()
            elif kind == "recognize" and isinstance(slide, Pronunciation):
                self.pronunciation_result(slide, result)
            else:
                self.show_feedback("")

        self.run_worker(run())

    def pronunciation_result(self, slide: Pronunciation, recognized: str) -> None:
        answers = slide.acceptedIpa or [slide.targetFr, *(slide.acceptedTranscripts or [])]
        if matches_answer(recognized, answers, ipa=bool(slide.acceptedIpa)):
            self.passed.add(slide.id)
            self.show_feedback(f"Dobrze. Rozpoznano: {recognized}")
            self.query_one("#next", Button).focus()
        else:
            self.passed.discard(slide.id)
            result = f"Rozpoznano: {recognized}." if recognized else "Nie udało się rozpoznać wypowiedzi."
            self.show_feedback(f"{result} Spróbuj ponownie.", error=True)

    def on_unmount(self) -> None:
        self.stop_recording_or_audio()
