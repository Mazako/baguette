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
from .audio import Clip, VOICES
from .banner import CourseBanner
from .lessons import CourseEntry, Flashcard, Listening, Note, Pronunciation, Slide, Translation
from .slides import SlideView


def slide_clips(lesson_id: str, slide: Slide, *, answers: bool = False) -> list[tuple[str, str]]:
    if answers:
        if isinstance(slide, Translation):
            texts = slide.answersFr
        elif isinstance(slide, Listening) and slide.choices:
            texts = [choice.textFr or choice.text for choice in slide.choices]
        else:
            return []
        lines = [("client", text) for text in texts]
    elif isinstance(slide, Flashcard):
        lines = [("narrator", slide.back.fr), ("narrator", slide.back.example.fr)]
    elif isinstance(slide, Listening):
        lines = [(u.role, u.textFr) for u in slide.utterances] if slide.utterances else [("narrator", slide.textFr)]
    elif isinstance(slide, Pronunciation):
        lines = [("narrator", slide.targetFr)]
    else:
        return []
    offset = sha256(f"{lesson_id}/{slide.id}".encode()).digest()[0] + answers
    voices = tuple(VOICES)
    assigned = {}
    clips = []
    for role, text in lines:
        voice = assigned.setdefault(role, voices[(offset + len(assigned)) % len(voices)])
        clips.append((text, voice))
    return clips


class LoadingScreen(Screen):
    BINDINGS = [Binding("escape", "dismiss", "Menu")]

    def __init__(self, entry: CourseEntry) -> None:
        super().__init__()
        self.entry = entry

    def compose(self) -> ComposeResult:
        yield Static(self.entry.lesson.title, classes="slide-title", markup=False)
        yield Static("Przygotowywanie dźwięków…", id="loading", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        self.run_worker(self.prepare())

    async def prepare(self) -> None:
        lesson = self.entry.lesson
        clips = dict.fromkeys(
            clip for slide in lesson.slides for answers in (False, True)
            for clip in slide_clips(lesson.id, slide, answers=answers)
        )
        status = self.query_one("#loading", Static)
        loop = asyncio.get_running_loop()
        try:
            for index, (text, voice) in enumerate(clips, 1):
                status.update(f"Przygotowywanie dźwięków… {index} / {len(clips)}")
                await loop.run_in_executor(self.app.audio_executor, self.app.audio.synthesize, text, voice)
        except Exception as error:
            status.update(f"Błąd przygotowania dźwięku: {error}\nWróć do menu klawiszem Esc, aby spróbować ponownie.")
            return
        if self.is_current:
            self.app.switch_screen(LessonScreen(self.entry))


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
        yield CourseBanner(id="wordmark")
        yield Static("Francuski od zera do A1", id="subtitle")
        entries = self.app.entries
        if entries:
            items = []
            for module, group in groupby(entries, key=lambda entry: entry.module):
                items.append(ListItem(Static(module, classes="module-label", markup=False), disabled=True))
                items.extend(LessonItem(entry, entry.lesson.id in self.app.completed) for entry in group)
            lessons = ListView(*items, id="lessons")
            lessons.border_title = "Lekcje"
            yield lessons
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
            self.app.push_screen(LoadingScreen(event.item.entry))

    def on_screen_resume(self) -> None:
        for item in self.query(LessonItem):
            item.refresh_status(item.entry.lesson.id in self.app.completed)


class LessonScreen(Screen):
    BINDINGS = [
        Binding("escape", "leave", "Menu"),
        Binding("left", "previous", "Wstecz", priority=True),
        Binding("right", "next", "Dalej", priority=True),
        Binding("up", "move_control(-1)", show=False, priority=True),
        Binding("down", "move_control(1)", "Wybierz", key_display="↑↓", priority=True),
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
        for transcript in self.query("#transcript"):
            transcript.display = slide.id in self.passed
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
        if action in ("previous", "next") and isinstance(self.focused, Input):
            return False
        if action == "move_control":
            return not self.busy
        return super().check_action(action, parameters)

    def action_move_control(self, direction: int) -> None:
        if isinstance(self.slide, Note):
            self.query_one("#slide-content", VerticalScroll).scroll_relative(y=direction, animate=False)
            return
        controls = [widget for widget in self.query("SlideView Button, SlideView Input") if not widget.disabled]
        if not controls:
            return
        if self.focused in controls:
            index = max(0, min(controls.index(self.focused) + direction, len(controls) - 1))
        else:
            index = 0 if direction > 0 else len(controls) - 1
        controls[index].focus()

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
            if isinstance(slide, Listening):
                self.call_after_refresh(self.query_one("#transcript").scroll_visible, animate=False)
        else:
            self.passed.discard(slide.id)
            self.show_feedback("Spróbuj ponownie." + explanation, error=True)

        if isinstance(slide, Listening) and slide.choices:
            clips = slide_clips(self.entry.lesson.id, slide, answers=True)
            index = next(i for i, choice in enumerate(slide.choices) if choice.id == value)
            self.speak([clips[index]], kind="answer")
        elif correct:
            if isinstance(slide, Translation):
                clips = slide_clips(self.entry.lesson.id, slide, answers=True)
                clips = [next(clip for clip in clips if matches_answer(value, [clip[0]]))]
            else:
                clips = slide_clips(self.entry.lesson.id, slide)
            self.speak(clips, kind="answer")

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
                if view.flipped:
                    self.query_one("#listen", Button).focus()
                else:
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
        self.speak(slide_clips(self.entry.lesson.id, self.slide), kind="listen")

    def speak(self, clips: list[tuple[str, str]], *, kind: str) -> None:
        audio = self.app.audio
        self.do_audio(
            "Odtwarzanie…",
            lambda stop: audio.speak(clips, stop),
            kind=kind,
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
        previous_focus = self.focused
        if kind == "answer":
            self.refresh_slide_controls()
        else:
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
            elif kind == "answer":
                self.refresh_slide_controls()
                if slide.id in self.passed:
                    self.query_one("#next", Button).focus()
                elif previous_focus is not None:
                    previous_focus.focus()
            elif kind == "recognize" and isinstance(slide, Pronunciation):
                self.pronunciation_result(slide, result)
            else:
                self.show_feedback("")
                if previous_focus is not None:
                    previous_focus.focus()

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
            self.query_one("#record", Button).focus()

    def on_unmount(self) -> None:
        self.stop_recording_or_audio()
