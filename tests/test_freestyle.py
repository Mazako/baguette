import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import numpy as np
from textual.widgets import Button, Input, Static

from baguette.app import Baguette
from baguette.audio import Audio, Clip


class FreestyleTests(unittest.IsolatedAsyncioTestCase):
    async def test_tts_generates_each_time_with_one_voice_per_visit(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            audio = Audio(root)
            voices = root / "voices"
            voices.mkdir()
            (voices / "luc.wav").touch()
            clip = Clip(np.zeros(16, dtype=np.float32), 16000)
            with (
                patch("baguette.screens.freestyle.choice", side_effect=["luc", "claire"]) as choose,
                patch.object(audio, "_generate_clip", return_value=clip) as generate,
                patch.object(audio, "play") as play,
            ):
                async with Baguette(root, audio=audio).run_test() as pilot:
                    await pilot.press("enter")
                    screen = pilot.app.screen
                    screen.query_one(Input).value = "Bonjour."
                    for _ in range(2):
                        await pilot.press("enter")
                        await screen.workers.wait_for_complete()
                    self.assertEqual(generate.call_count, 2)
                    generate.assert_called_with("Bonjour.", voices / "luc.wav")
                    self.assertEqual(play.call_count, 2)
                    self.assertFalse((root / "cache").exists())
                    choose.assert_called_once()
                    await pilot.press("escape", "enter")
                    self.assertIn("Claire", str(pilot.app.screen.query_one("#objective", Static).render()))

    async def test_stt_transcribes_and_releases_microphone_on_exit(self):
        with TemporaryDirectory() as temporary:
            audio = Mock(spec=Audio)
            audio.transcribe_freestyle.return_value = "Un café."
            async with Baguette(Path(temporary), audio=audio).run_test() as pilot:
                await pilot.press("down", "enter")
                screen = pilot.app.screen
                for _ in range(2):
                    screen.query_one(Button).press()
                    await pilot.pause()
                await screen.workers.wait_for_complete()
                audio.transcribe_freestyle.assert_called_once_with(audio.stop_recording.return_value)
                self.assertIn("Un café.", str(screen.query_one("#feedback", Static).render()))
                screen.query_one(Button).press()
                await pilot.pause()
                await pilot.press("escape")
                audio.cancel_recording.assert_called_once()
