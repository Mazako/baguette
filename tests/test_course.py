import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from PIL import Image
from textual.widgets import Button, Input, ListView, Static
from textual_image.widget import TGPImage

from baguette.answers import matches_answer
from baguette.app import Baguette
from baguette.audio import Clip
from baguette.lessons import discover_lessons
from baguette.progress import Progress
from baguette.screens import LessonItem


class FakeAudio:
    def __init__(self):
        self.prepared = []
        self.played = []
        self.recording = False
        self.replayed = []
        self.ipa_calls = []
        self.results = iter(("« Bonjour ! Ça va ? »", "tu", "ty"))

    def synthesize(self, text, voice):
        self.prepared.append((text, voice))

    def speak(self, clips, stop):
        assert all(clip in self.prepared for clip in clips)
        self.played.append(clips)

    def play(self, clip, stop):
        self.replayed.append(clip)

    def start_recording(self):
        self.recording = True

    def stop_recording(self):
        self.recording = False
        return Mock(spec=Clip)

    def cancel_recording(self):
        self.recording = False

    def recognize(self, clip, ipa):
        self.ipa_calls.append(ipa)
        return next(self.results)


def create_lesson(root):
    directory = root / "lessons/01-wymowa/01-proba"
    directory.mkdir(parents=True)
    Image.new("RGB", (32, 24)).save(directory / "cup.png")
    document = {
        "version": 1,
        "id": "proba",
        "title": "Próba Baguette",
        "objectivePl": "Sprawdzić nawigację i odpowiedzi.",
        "slides": [
            {
                "id": "note", "type": "note", "title": "Wprowadzenie",
                "blocks": [
                    {"type": "text", "text": "Cześć!"},
                    {"type": "list", "items": ["Jeden", "Dwa"]},
                    {"type": "table", "headers": ["PL", "FR"], "rows": [["kawa", "café"]]},
                ],
            },
            {
                "id": "card", "type": "flashcard",
                "front": {"pl": "kawa", "image": {"path": "cup.png", "altPl": "Filiżanka"}},
                "back": {
                    "fr": "un café",
                    "partOfSpeech": "noun",
                    "example": {"fr": "Je voudrais un café.", "pl": "Poproszę kawę."},
                    "forms": {"plural": "des cafés"},
                },
            },
            {"id": "translate", "type": "translation", "promptPl": "kawa", "answersFr": ["café"]},
            {
                "id": "hear", "type": "listening", "mode": "recognize", "promptPl": "Co słyszysz?",
                "textFr": "Bonjour.", "choices": [{"id": "a", "text": "Cześć", "textFr": "Bonjour."}, {"id": "b", "text": "Do widzenia", "textFr": "Au revoir."}],
                "correctChoiceId": "a", "explanationPl": "To powitanie.",
            },
            {
                "id": "dialogue", "type": "listening", "mode": "extract", "promptPl": "Wpisz cenę.",
                "utterances": [
                    {"role": "client", "textFr": "Ça coûte combien ?"},
                    {"role": "serveur", "textFr": "Deux euros."},
                ],
                "answers": ["2"],
            },
            {"id": "speak", "type": "pronunciation", "targetFr": "Bonjour, ça va ?"},
            {"id": "ipa", "type": "pronunciation", "targetFr": "tu", "acceptedIpa": ["ty"]},
        ],
    }
    path = directory / "lesson.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path, document


class CourseTests(unittest.IsolatedAsyncioTestCase):
    async def test_full_lesson_and_persisted_completion(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            create_lesson(root)
            audio = FakeAudio()
            with (
                patch.dict("os.environ", {"NO_COLOR": "1"}),
                patch("textual_image.renderable.tgp._send_tgp_message") as send_image,
            ):
                await self.run_lesson(root, audio, send_image)
            self.assertEqual(Progress(root / ".baguette" / "data.json").read(), {"proba"})
            async with Baguette(root, kitty=False).run_test() as pilot:
                item = pilot.app.screen.query_one(LessonItem)
                self.assertIn("✓", str(item.title_label.render()))

    async def run_lesson(self, root, audio, send_image):
        async with Baguette(root, audio=audio, kitty=True).run_test(size=(100, 40)) as pilot:
            await pilot.press("enter")
            screen = pilot.app.screen
            await pilot.press("right")
            self.assertEqual(screen.index, 1)
            image = screen.query_one("#card-image", TGPImage)
            strips = image.render_lines(image.size.region)
            image_id = next(
                call.kwargs["i"] for call in reversed(send_image.call_args_list) if call.kwargs.get("a") == "p"
            )
            placeholder = next(segment for strip in strips for segment in strip if "\U0010eeee" in segment.text)
            self.assertEqual(
                placeholder.style.color.triplet, ((image_id >> 16) & 255, (image_id >> 8) & 255, image_id & 255),
            )
            await pilot.press("right")
            self.assertEqual(screen.index, 1)
            await pilot.press("enter")
            self.assertFalse(screen.query("#card-image"))
            await pilot.press("right")

            field = screen.query_one("#answer", Input)
            field.value = "cafe"
            await pilot.press("enter")
            self.assertTrue(screen.query_one("#next", Button).disabled)
            field.value = " CAFÉ ! "
            await pilot.press("enter")
            await pilot.press("right")

            self.assertTrue(screen.query_one("#choice-0", Button).disabled)
            await pilot.press("down")
            self.assertEqual(screen.focused.id, "listen")
            await pilot.press("enter")
            await screen.workers.wait_for_complete()
            self.assertEqual(screen.focused.id, "choice-0")
            await pilot.press("down")
            self.assertEqual(screen.focused.id, "choice-1")
            await pilot.press("enter")
            self.assertTrue(screen.query_one("#next", Button).disabled)
            self.assertEqual(audio.played[-1][0][0], "Au revoir.")
            await pilot.press("up")
            self.assertEqual(screen.focused.id, "choice-0")
            await pilot.press("enter")
            self.assertEqual(audio.played[-1][0][0], "Bonjour.")
            self.assertIn("To powitanie.", str(screen.query_one("#feedback", Static).render()))
            await pilot.press("right")

            await pilot.press("enter")
            await pilot.pause()
            self.assertEqual(audio.played[-1][1][0], "Deux euros.")
            screen.query_one("#answer", Input).value = "2"
            await pilot.press("enter")
            await pilot.press("right")

            self.assertEqual(audio.played[-1], audio.played[-2])

            self.assertEqual(str(screen.query_one(".slide-title", Static).content), "Bonjour ça va")

            for correct in (True, False, True):
                await pilot.pause(0.22)
                if screen.focused.id == "listen":
                    await pilot.press("down")
                self.assertEqual(screen.focused.id, "record")
                await pilot.press("enter")
                self.assertTrue(audio.recording)
                await pilot.pause(0.22)
                await pilot.press("enter")
                await screen.workers.wait_for_complete()
                self.assertEqual(
                    screen.query_one("#next", Button).disabled, not correct,
                    str(screen.query_one("#feedback", Static).render()),
                )
                if correct:
                    await pilot.press("right")
                else:
                    await pilot.press("down")
                    self.assertEqual(screen.focused.id, "replay")
                    await pilot.press("enter")
                    await screen.workers.wait_for_complete()
                    self.assertEqual(audio.replayed, [screen.clip])
                    await pilot.press("up")

            self.assertEqual(audio.ipa_calls, [False, True, True])
            self.assertIsInstance(pilot.app.screen.query_one("#lessons"), ListView)

    async def test_flashcard_mode_uses_cards_from_each_lesson(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, document = create_lesson(root)
            other = path.parent.with_name("02-powtorka")
            other.mkdir()
            (other / "cup.png").write_bytes((path.parent / "cup.png").read_bytes())
            document["id"] = "powtorka"
            (other / "lesson.json").write_text(json.dumps(document))
            audio = FakeAudio()
            async with Baguette(root, audio=audio, kitty=False).run_test() as pilot:
                await pilot.press("down", "down", "enter")
                screen = pilot.app.screen
                self.assertEqual(screen.session.title, "Tryb fiszek")
                for source in (path.parent, other):
                    self.assertEqual(screen.entry.image_path(screen.slide.front.image), (source / "cup.png").resolve())
                    self.assertFalse(screen.can_advance())
                    await pilot.press("enter")
                    await pilot.click("#listen")
                    await screen.workers.wait_for_complete()
                    await pilot.press("right")
                self.assertEqual(len(audio.played), 2)
                self.assertIsInstance(pilot.app.screen.query_one("#lessons"), ListView)
                self.assertFalse((root / ".baguette" / "data.json").exists())

    async def test_flashcard_game_retries_and_counts_only_mastered_cards(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, document = create_lesson(root)
            other = path.parent.with_name("02-herbata")
            other.mkdir()
            (other / "cup.png").write_bytes((path.parent / "cup.png").read_bytes())
            card = document["slides"][1]
            card["front"]["pl"] = "herbata"
            card["back"]["fr"] = "un thé"
            (other / "lesson.json").write_text(json.dumps(document | {"id": "herbata", "slides": [card]}))
            async with Baguette(root, kitty=False).run_test() as pilot:
                with patch("baguette.screens.flashcard_game.shuffle", side_effect=list.reverse) as shuffle_deck:
                    await pilot.press("down", "down", "down", "enter")
                    shuffle_deck.assert_called_once()
                screen = pilot.app.screen
                for prompt, progress, answer in [
                    ("herbata", "0 / 2", "błąd"),
                    ("kawa", "0 / 2", " UN CAFÉ! "),
                    ("herbata", "1 / 2", "un thé"),
                ]:
                    self.assertIn(prompt, str(screen.query_one(".slide-title", Static).render()))
                    self.assertIn(progress, str(screen.query_one("#position", Static).render()))
                    self.assertIsInstance(screen.focused, Input)
                    screen.focused.value = answer
                    await pilot.press("enter")
                    self.assertEqual(screen.query_one("#feedback").has_class("error"), answer == "błąd")
                self.assertIn("2 / 2", str(screen.query_one("#position", Static).render()))
                await pilot.press("enter")
                self.assertIsInstance(pilot.app.screen.query_one("#lessons"), ListView)
                self.assertFalse((root / ".baguette" / "data.json").exists())

    async def test_app_migrates_existing_progress(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            previous = root / "data.json"
            Progress(previous).complete("proba")

            async with Baguette(root, audio=FakeAudio()).run_test() as pilot:
                self.assertEqual(pilot.app.completed, {"proba"})

            self.assertFalse(previous.exists())
            self.assertEqual(Progress(root / ".baguette" / "data.json").read(), {"proba"})

    def test_invalid_lesson_does_not_hide_the_valid_one(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, document = create_lesson(root)
            bad = path.parent.with_name("02-bledna") / "lesson.json"
            bad.parent.mkdir()
            document["slides"] = [document["slides"][3] | {"correctChoiceId": "brak"}]
            bad.write_text(json.dumps(document))
            with self.assertLogs("baguette.lessons", level="ERROR") as logs:
                entries, errors = discover_lessons(root / "lessons")
            self.assertEqual([entry.lesson.id for entry in entries], ["proba"])
            self.assertIn("Niepoprawna lekcja", errors[0])
            self.assertIn("correctChoiceId must refer to one of the choices.", logs.output[0])

    def test_corrupt_progress_is_preserved(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "data.json"
            path.write_text("{")
            with self.assertRaises(ValueError):
                Progress(path).complete("proba")
            self.assertEqual(path.read_text(), "{")

    def test_answer_normalization_keeps_french_spelling(self):
        self.assertTrue(matches_answer("  C’EST   UN CAFÉ ! ", ["C'est un café."]))
        self.assertFalse(matches_answer("cafe", ["café"]))
        self.assertTrue(matches_answer("t y", ["ty"], ipa=True))
        self.assertFalse(matches_answer("tu", ["ty"], ipa=True))
