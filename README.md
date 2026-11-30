# Baguette

Baguette to terminalowy kurs francuskiego od zera do A1. Aplikacja działa w Pythonie 3.12 z Textualem. Uruchom ją w Kitty, aby zobaczyć obrazy na fiszkach.

## Uruchomienie

```sh
uv sync --locked
uv run --locked python -m baguette
```

Menu wczytuje zatwierdzone lekcje z `lessons/*/*/lesson.json`. Stan materiałów znajdziesz w [rejestrze lekcji](docs/lesson-progress.md). Postęp ucznia zapisuje się lokalnie w `data.json`.

## Lokalne audio na Macu z Apple Silicon

```sh
uv sync --locked --extra audio
uv run --locked --extra audio python -m baguette setup-audio
uv run --locked --extra audio python -m baguette
```

Konfiguracja pobiera kilka GB wag i generuje próbki głosów w `.baguette/`. Po przygotowaniu modeli synteza i rozpoznawanie działają lokalnie. Przy pierwszym nagraniu macOS może poprosić o dostęp do mikrofonu dla terminala.

## Testy

```sh
uv run --locked python -m unittest discover -s tests -v
```

Testy przebiegu lekcji podstawiają wyniki audio, dzięki czemu działają bez pobierania modeli. [Format lekcji](docs/lesson-format.md) · [Specyfikacja techniczna](docs/baguette-spec.md)
