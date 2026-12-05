# Baguette

![Tekstowe logo BAGUETTE z powiewającą flagą Francji](docs/assets/baguette.gif)

**Baguette to aplikacja terminalowa do nauki francuskiego od zera do A1.** W lekcji demonstracyjnej poznajesz słowo *une soupe*, słuchasz rozmowy z kelnerem, a na koniec samodzielnie mówisz do mikrofonu *Une soupe, s’il vous plaît*. Całą lekcję przechodzisz z klawiatury. Francuskie głosy i rozpoznawanie Twoich wypowiedzi działają lokalnie na Macu.

Po wybraniu lekcji Baguette wczytuje jej slajdy z JSON-a i przygotowuje brakujące nagrania. Podczas ćwiczeń odtwarza je z dysku, a po ukończeniu lekcji zapisuje Twój postęp. Interfejs jest napisany w Pythonie 3.12 z użyciem Textuala.

## Zajrzyj do lekcji

W demonstracyjnej lekcji zamawiasz zupę po francusku. Poniżej możesz przejrzeć wszystkie pięć typów slajdów, w tym trzy warianty słuchania i dwa sposoby sprawdzania wymowy.

### Notatka

Na przykładzie *tu* i *tout* poznajesz różnicę między francuskimi samogłoskami /y/ i /u/. Wskazówki dotyczące ułożenia ust i języka przydadzą Ci się później przy mikrofonie.

![Notatka o wymowie tu i tout z tabelą francuskich przykładów i polskich znaczeń](docs/assets/slajdy/notatka.png)

<details>
<summary><strong>Fiszka</strong> · przypomnij sobie słowo i odwróć kartę</summary>

Widzisz zdjęcie i słowo „zupa”. Spróbuj podać francuską nazwę razem z rodzajnikiem.

![Przód fiszki ze zdjęciem zupy i przyciskiem odwracania](docs/assets/slajdy/fiszka-przod.png)

Po odwróceniu widzisz *une soupe*, liczbę mnogą *des soupes* i przykład użycia. Przycisk odtwarzania pozwala usłyszeć słowo, a potem całe zamówienie.

![Tył fiszki ze zwrotem Une soupe, s’il vous plaît i jego polskim tłumaczeniem](docs/assets/slajdy/fiszka-tyl.png)

Zdjęcie zupy wykonał THOR, a wykadrował je David Levy. [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Soup_Bowl_(cropped).jpg) · [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/)

</details>

<details>
<summary><strong>Tłumaczenie</strong> · wpisz odpowiedź po francusku</summary>

Tym razem masz tylko polskie słowo „zupa”. Wpisujesz francuski odpowiednik z rodzajnikiem i zatwierdzasz odpowiedź. Po poprawnym rozwiązaniu usłyszysz *une soupe*.

![Ćwiczenie tłumaczenia z wpisaną odpowiedzią une soupe](docs/assets/slajdy/tlumaczenie.png)

</details>

<details>
<summary><strong>Słuchanie</strong> · rozpoznaj słowo, wyłap szczegół i odpowiedz rozmówcy</summary>

**Rozpoznaj słowo.** Słyszysz jedno słowo i wybierasz strzałkami między *tu* a *tout*.

![Wybór między tu a tout po odsłuchaniu nagrania](docs/assets/slajdy/sluchanie-rozpoznaj.png)

**Wyłap szczegół.** Słuchasz rozmowy z kelnerem i wpisujesz po polsku, co zamówił klient. Po poprawnej odpowiedzi możesz przeczytać dialog w obu językach.

![Rozwiązane zadanie z odpowiedzią „zupę” i francusko-polską transkrypcją dialogu](docs/assets/slajdy/sluchanie-dialog.png)

**Odpowiedz rozmówcy.** Słuchasz propozycji kelnera i wybierasz kwestię pasującą do tego, co usłyszałeś. Po zatwierdzeniu opcji słyszysz, jak brzmi wybrana odpowiedź.

![Dwie odpowiedzi na propozycję kelnera, jedna o zupie, druga o herbacie](docs/assets/slajdy/sluchanie-odpowiedz.png)

</details>

<details>
<summary><strong>Wymowa</strong> · nagraj słowo albo całe zdanie</summary>

**Głoski w słowie.** Odsłuchujesz wzór, nagrywasz *tu* i możesz porównać obie wersje na słuch. Aplikacja pokazuje głoski rozpoznane w Twojej próbie.

![Ćwiczenie wymowy słowa tu z rozpoznanym ciągiem głosek ty](docs/assets/slajdy/wymowa-gloski.png)

**Treść wypowiedzi.** Na koniec mówisz *Une soupe, s’il vous plaît*. Aplikacja zapisuje rozpoznane słowa i sprawdza, czy udało Ci się złożyć zamówienie.

![Ćwiczenie mówienia z rozpoznanym zamówieniem Une soupe, s’il vous plaît](docs/assets/slajdy/wymowa-zdanie.png)

</details>

## Tryby freestyle i fiszki

W menu głównym wybierz jeden z trybów dostępnych poza lekcjami. Tryb fiszek i Gra w fiszki korzystają z kart ze wszystkich wczytanych lekcji.

- **TTS freestyle** — wpisz dowolny tekst po francusku i naciśnij `Enter` lub wybierz **Odczytaj**. Baguette losuje głos przy każdym wejściu do trybu i używa go do wszystkich odczytów aż do powrotu do menu. Dźwięk jest generowany na bieżąco i odtwarzany z pamięci.
- **STT freestyle** — wybierz **Nagraj**, powiedz coś po francusku i wybierz **Zakończ nagranie**. Na ekranie pojawi się transkrypcja Twojej wypowiedzi.
- **Tryb fiszek** — przypomnij sobie francuskie hasło, odwróć kartę i odsłuchaj wymowę.
- **Gra w fiszki** — wpisuj po francusku hasła z potasowanej talii i zatwierdzaj je klawiszem `Enter`. Po błędzie zobaczysz poprawną odpowiedź, a karta wróci na koniec kolejki. Runda kończy się, gdy poprawnie odpowiesz na wszystkie karty.

## Wymagania

Do pełnego kursu potrzebujesz **macOS na Macu z Apple Silicon**, terminala **Kitty**, narzędzia **uv** i mikrofonu. Kitty wyświetla zdjęcia na fiszkach, a lokalne modele mowy korzystają z Apple Silicon.

## Uruchomienie w Kitty

Przy pierwszym uruchomieniu przygotuj środowisko i modele głosowe.

```sh
uv sync --locked --extra audio
uv run --locked --extra audio python -m baguette setup-audio
```

Kurs uruchamiaj poleceniem `uv run --locked --extra audio python -m baguette`. Menu wczytuje lekcje z `lessons/*/*/lesson.json`. Stan materiałów znajdziesz w [rejestrze lekcji](docs/lesson-progress.md). Postęp ucznia zapisuje się lokalnie w `.baguette/data.json`.

Konfiguracja pobiera kilka GB wag i generuje próbki głosów w `.baguette/`. Po przygotowaniu modeli synteza i rozpoznawanie działają lokalnie. Przy pierwszym nagraniu macOS może poprosić o dostęp do mikrofonu dla terminala.

Postęp konfiguracji audio, komunikaty diagnostyczne i wyjście standardowe aplikacji trafiają do `.baguette/textual.log`.

## Modele mowy

| Model | Rola w Baguette |
| --- | --- |
| [Qwen3-TTS 1.7B VoiceDesign · 8-bit](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit) | Podczas konfiguracji tworzy z opisów cztery francuskie głosy: Camille, Luc, Claire i Hugo. |
| [Qwen3-TTS 1.7B Base · 8-bit](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit) | Na podstawie tekstu i próbki głosu generuje nagrania do lekcji i odczytuje tekst wpisany w trybie TTS freestyle. Każdy rozmówca zachowuje swój głos w obrębie dialogu. |
| [Qwen3-ASR 1.7B · 8-bit](https://huggingface.co/mlx-community/Qwen3-ASR-1.7B-8bit) | Rozpoznaje francuskie wypowiedzi w zadaniach z transkrypcją oraz w trybie STT freestyle. |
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
