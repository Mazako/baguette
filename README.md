# Baguette

![Tekstowe logo BAGUETTE z powiewającą flagą Francji](docs/assets/baguette.gif)

Baguette to terminalowy kurs francuskiego od zera do A1. Aplikacja działa w Pythonie 3.12 z Textualem.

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
