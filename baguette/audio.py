from __future__ import annotations

import json
import wave
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from hashlib import sha256
from math import gcd
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event, RLock
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    import numpy as np
    from mlx_audio.stt.models.whisper import Model as WhisperModel
    from mlx_audio.stt.models.whisper.whisper import STTOutput
    from mlx_audio.tts.models.qwen3_tts import Model as QwenModel
    from numpy.typing import NDArray

MODELS = {
    "voice-design": "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit",
    "tts": "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit",
    "whisper": "mlx-community/whisper-large-v3-turbo-asr-fp16",
    "ipa": "Cnam-LMSSC/wav2vec2-french-phonemizer-v2",
}

VOICES = {
    "camille": "A native metropolitan French female speaker, clear and calm, medium pitch.",
    "luc": "A native metropolitan French male speaker, warm, low voice, clear articulation.",
    "claire": (
        "A mature native metropolitan French woman with a low alto speaking voice, "
        "warm, rounded resonance, relaxed delivery and clear conversational articulation."
    ),
    "hugo": "A native metropolitan French male speaker, lighter timbre, clear conversational speech.",
}

VOICE_TEXT = "Bonjour. Est-ce que vous avez un moment ? Je voudrais vous poser une question."


class AudioError(RuntimeError):
    pass


@dataclass(frozen=True)
class Clip:
    samples: NDArray[np.float32]
    rate: int

    def at_rate(self, rate: int) -> NDArray[np.float32]:
        if self.rate == rate:
            return self.samples

        from scipy.signal import resample_poly

        divisor = gcd(self.rate, rate)
        return resample_poly(self.samples, rate // divisor, self.rate // divisor).astype("float32")


class Audio:
    def __init__(self, directory: Path) -> None:
        try:
            from tqdm import tqdm
        except ImportError:
            pass
        else:
            tqdm.set_lock(RLock())
        self.directory = directory
        self._recording = None
        self._parts = []
        self._overrun = False
        self._tts = None
        self._whisper = None
        self._ipa = None

    def _model_path(self, name: str) -> Path:
        path = self.directory / "models" / name
        if not (path / "config.json").is_file():
            raise AudioError("Brak modelu audio. Uruchom setup-audio.")
        return path

    def start_recording(self) -> None:
        import sounddevice as sd

        if self._recording is not None:
            raise AudioError("Nagranie jest już w toku.")
        self._parts = []
        self._overrun = False

        def collect(data, frames, time, status):
            if status.input_overflow:
                self._overrun = True
            self._parts.append(data[:, 0].copy())

        stream = sd.InputStream(channels=1, dtype="float32", callback=collect)
        try:
            stream.start()
        except Exception:
            stream.close()
            raise
        self._recording = stream

    def cancel_recording(self) -> None:
        stream = self._recording
        self._recording = None
        if stream is not None:
            try:
                stream.abort()
            finally:
                stream.close()
        self._parts = []

    def stop_recording(self) -> Clip:
        import numpy as np

        stream = self._recording
        if stream is None:
            raise AudioError("Najpierw rozpocznij nagranie.")
        self._recording = None
        rate = round(stream.samplerate)
        try:
            stream.stop()
        finally:
            stream.close()
        parts, self._parts = self._parts, []
        if not parts or self._overrun:
            raise AudioError("Nie udało się nagrać całej próby. Spróbuj ponownie.")
        return Clip(np.concatenate(parts), rate)

    def play(self, clip: Clip, stop: Event) -> None:
        import sounddevice as sd

        if stop.is_set():
            return
        rate = round(sd.query_devices(kind="output")["default_samplerate"])
        samples = clip.at_rate(rate)
        with sd.OutputStream(samplerate=rate, channels=1, dtype="float32") as stream:
            for index in range(0, len(samples), 1024):
                if stop.is_set():
                    stream.abort()
                    return
                stream.write(samples[index:index + 1024].reshape(-1, 1))

    def speak(self, clips: Iterable[tuple[str, str]], stop: Event) -> None:
        for text, voice in clips:
            if stop.is_set():
                return
            self.play(read_wave(self.synthesize(text, voice)), stop)

    def synthesize(self, text: str, voice: str) -> Path:
        reference = self.directory / "voices" / f"{voice}.wav"
        if not reference.is_file():
            raise AudioError("Brak próbki głosu. Uruchom setup-audio.")
        key = json.dumps([MODELS["tts"], voice, VOICE_TEXT, text], ensure_ascii=False).encode()
        digest = sha256(key + reference.read_bytes()).hexdigest()
        path = self.directory / "cache" / f"{digest}.wav"
        if path.exists():
            return path

        from mlx_audio.tts.utils import load_model

        if self._tts is None:
            self._tts = cast("QwenModel", load_model(self._model_path("tts")))
        results = self._tts.generate(
            text=text, lang_code="french", ref_audio=str(reference), ref_text=VOICE_TEXT
        )
        write_wave(path, collect_audio(results))
        return path

    def recognize(self, clip: Clip, ipa: bool) -> str:
        samples = clip.at_rate(16000)
        if ipa:
            import torch
            from transformers import AutoModelForCTC, AutoProcessor

            if self._ipa is None:
                path = self._model_path("ipa")
                processor = AutoProcessor.from_pretrained(path, local_files_only=True)
                model = AutoModelForCTC.from_pretrained(path, local_files_only=True, use_safetensors=True)
                self._ipa = processor, model.eval()
            processor, model = self._ipa
            inputs = processor(samples, sampling_rate=16000, return_tensors="pt")
            with torch.inference_mode():
                tokens = model(**inputs).logits.argmax(dim=-1)
            return processor.batch_decode(tokens, skip_special_tokens=True)[0].strip()

        from mlx_audio.stt.utils import load_model

        if self._whisper is None:
            self._whisper = cast("WhisperModel", load_model(self._model_path("whisper")))
        result = self._whisper.generate(samples, language="fr", task="transcribe", temperature=0.0, stream=False)
        return cast("STTOutput", result).text.strip()


def collect_audio(results) -> Clip:
    import numpy as np

    parts = list(results)
    if not parts:
        raise AudioError("Model nie wygenerował dźwięku.")
    samples = np.concatenate([np.asarray(item.audio, dtype=np.float32).reshape(-1) for item in parts])
    return Clip(samples, int(parts[0].sample_rate))


def read_wave(path: Path) -> Clip:
    import numpy as np

    with wave.open(str(path)) as file:
        rate = file.getframerate()
        samples = np.frombuffer(file.readframes(file.getnframes()), dtype="<i2").astype(np.float32)
        samples /= 32768
    return Clip(samples, rate)


def write_wave(path: Path, clip: Clip) -> None:
    import numpy as np

    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".wav", delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        samples = (np.clip(clip.samples, -1, 1) * 32767).astype("<i2")
        with wave.open(str(temporary_path), "wb") as file:
            file.setparams((1, 2, clip.rate, 0, "NONE", ""))
            file.writeframes(samples.tobytes())
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def prepare_audio(directory: Path, report: Callable[[str], None] = print) -> None:
    from huggingface_hub import snapshot_download
    from mlx_audio.tts.utils import load_model

    for name, repo in MODELS.items():
        report(f"Pobieranie {repo}…")
        snapshot_download(
            repo_id=repo,
            local_dir=directory / "models" / name,
            ignore_patterns=["*.bin", "*.onnx", "*.h5", "*.msgpack"],
        )

    designer = None
    for voice, instruction in VOICES.items():
        reference = directory / "voices" / f"{voice}.wav"
        if reference.exists():
            continue
        if designer is None:
            designer = cast("QwenModel", load_model(directory / "models" / "voice-design"))
        report(f"Tworzenie lokalnego głosu {voice}…")
        results = designer.generate_voice_design(VOICE_TEXT, instruct=instruction, language="french")
        write_wave(reference, collect_audio(results))
    report("Modele i próbki głosów są gotowe.")
