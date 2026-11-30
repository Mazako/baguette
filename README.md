# Baguette

![Tekstowe logo BAGUETTE z powiewającą flagą Francji](docs/assets/baguette.gif)

**Baguette to aplikacja terminalowa do nauki francuskiego od zera do A1.** W lekcji demonstracyjnej poznajesz słowo *une soupe*, słuchasz rozmowy z kelnerem, a na koniec samodzielnie mówisz do mikrofonu *Une soupe, s’il vous plaît*. Całą lekcję przechodzisz z klawiatury. Francuskie głosy i rozpoznawanie Twoich wypowiedzi działają lokalnie na Macu.

Po wybraniu lekcji Baguette wczytuje jej slajdy z JSON-a i przygotowuje brakujące nagrania. Podczas ćwiczeń odtwarza je z dysku, a po ukończeniu lekcji zapisuje Twój postęp. Interfejs jest napisany w Pythonie 3.12 z użyciem Textuala.

## Wymagania

Do pełnego kursu potrzebujesz **macOS na Macu z Apple Silicon**, terminala **Kitty**, narzędzia **uv** i mikrofonu. Kitty wyświetla zdjęcia na fiszkach, a lokalne modele mowy korzystają z Apple Silicon.

## Uruchomienie w Kitty

Przy pierwszym uruchomieniu przygotuj środowisko i modele głosowe.

```sh
uv sync --locked --extra audio
uv run --locked --extra audio python -m baguette setup-audio
```

Kurs uruchamiaj poleceniem `uv run --locked --extra audio python -m baguette`. Menu wczytuje lekcje z `lessons/*/*/lesson.json`. Stan materiałów znajdziesz w [rejestrze lekcji](docs/lesson-progress.md). Postęp ucznia zapisuje się lokalnie w `data.json`.

Konfiguracja pobiera kilka GB wag i generuje próbki głosów w `.baguette/`. Po przygotowaniu modeli synteza i rozpoznawanie działają lokalnie. Przy pierwszym nagraniu macOS może poprosić o dostęp do mikrofonu dla terminala.

## Modele mowy

| Model | Rola w Baguette |
| --- | --- |
| [Qwen3-TTS 1.7B VoiceDesign · 8-bit](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit) | Podczas konfiguracji tworzy z opisów cztery francuskie głosy: Camille, Luc, Nora i Hugo. |
| [Qwen3-TTS 1.7B Base · 8-bit](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit) | Na podstawie tekstu i próbki wybranego głosu nagrywa słowa, przykłady i dialogi. Każdy rozmówca zachowuje swój głos w obrębie dialogu. |
| [Whisper large-v3-turbo · FP16](https://huggingface.co/mlx-community/whisper-large-v3-turbo-asr-fp16) | Zapisuje Twoją wypowiedź po francusku. Aplikacja porównuje transkrypcję z odpowiedziami dopuszczonymi w lekcji. |
| [wav2vec2 French Phonemizer v2 · CNAM](https://huggingface.co/Cnam-LMSSC/wav2vec2-french-phonemizer-v2) | W wybranych ćwiczeniach wymowy rozpoznaje głoski z nagrania. Gdy mówisz *tu*, aplikacja sprawdza, czy model rozpoznał /ty/. |

## Tworzenie lekcji

Lekcje generujemy w Codexie za pomocą skilla `baguette-lesson` z katalogu `.agents/skills/`. [Instrukcja skilla](.agents/skills/baguette-lesson/SKILL.md)

Otwórz repozytorium w Codexie i wpisz:

> $baguette-lesson Przygotuj kolejną lekcję z sylabusa.

Codex przedstawi Ci plan po niezależnej recenzji. Po Twoich uwagach przygotuje lekcję i materiały, przekaże je do drugiej recenzji i pokaże Ci gotową wersję. Po Twojej akceptacji zapisze ją w `lessons/` i zaktualizuje rejestr lekcji.

## Testy

```sh
uv run --locked python -m unittest discover -s tests -v
```

Testy przebiegu lekcji podstawiają wyniki audio, dzięki czemu działają bez pobierania modeli. [Format lekcji](docs/lesson-format.md) · [Specyfikacja techniczna](docs/baguette-spec.md)
