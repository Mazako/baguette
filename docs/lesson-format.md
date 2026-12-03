# Format lekcji JSON

Specyfikacja v1 do przeglądu. Jeden plik opisuje jedną lekcję. Każdy wpis w tablicy `slides` odpowiada jednemu slajdowi TUI, a kolejność wpisów wyznacza kolejność nauki.

## Struktura lekcji

| Pole | Typ | Znaczenie |
| --- | --- | --- |
| `version` | liczba całkowita | Wersja formatu. W tym dokumencie `1`. |
| `id` | tekst | Stały identyfikator lekcji, unikalny w kursie. |
| `title` | tekst | Polski tytuł lekcji. |
| `objectivePl` | tekst | Cel lekcji po polsku, opisany jako konkretna umiejętność ucznia. |
| `slides` | tablica obiektów | Co najmniej jeden slajd. |

Każdy slajd ma obowiązkowe pola `id` i `type`. Identyfikator slajdu jest unikalny w obrębie lekcji. Wartość `type` określa zestaw pól slajdu. Pola opisane jako opcjonalne można pominąć. Pola tekstowe są niepuste. Plik zapisujemy w UTF-8, z francuskimi znakami w tekście.

Typy mogą się powtarzać w dowolnej kolejności. Lekcja może zawierać kilka notatek i fiszek przeplatanych ćwiczeniami. Każdy slajd ma własne `id`, także gdy jego `type` się powtarza.

## Typy slajdów

### `note` — notatka teoretyczna

Zawiera `title` oraz niepustą tablicę `blocks`. Bloki pojawiają się w podanej kolejności.

| Typ bloku (`type`) | Pola |
| --- | --- |
| `text` | `text` z treścią akapitu. |
| `list` | `items`, niepusta tablica tekstów. |
| `table` | `headers`, niepusta tablica nagłówków. `rows`, niepusta tablica wierszy. Każdy wiersz to tablica tekstów o tej samej długości co `headers`. |

### `flashcard` — fiszka

- `front.pl` to polskie znaczenie, a `front.image` to obraz. Przód pokazuje obie informacje.
- `back.fr` to francuskie słowo lub zwrot. W hasłach rzeczownikowych stosujemy rodzajnik określony (`le`, `la`, `l’` lub `les`), np. `le café`. W zdaniu przykładowym dobieramy rodzajnik do znaczenia, np. `Un café, merci.`
- `back.partOfSpeech` określa rodzaj hasła. Wartości to `noun`, `adjective`, `verb`, `adverb`, `expression` lub `other`.
- `back.example.fr` i `back.example.pl` zawierają obowiązkowy przykład użycia w codziennej sytuacji i jego polskie tłumaczenie.
- `back.forms` jest wymagane dla przymiotników i opcjonalne dla pozostałych haseł. Odwrotna strona pokazuje wszystkie podane formy.

| Rodzaj hasła | Dopuszczalne pola w `back.forms` |
| --- | --- |
| `noun` | `plural`, np. `les cafés`. |
| `adjective` | Podaj formę męską w `back.fr` i obowiązkową formę żeńską w `feminine`, np. `grand` → `grande`. Przy identycznej pisowni powtórz hasło, np. `rouge` → `rouge`. Możesz też podać `degrees`. Obiekt `degrees` zawiera `comparative` i `superlative`, np. `plus chaud` i `le plus chaud`. |
| `verb` | `exampleForm` z odmienioną formą używaną w zdaniu. Bezokolicznik podajemy w `back.fr`. |

**Stopniowanie jest dostępne od pierwszej fiszki z przymiotnikiem.** Dodajemy je, gdy dany przymiotnik naturalnie się stopniuje. Formy nieregularne można wpisać wprost, np. `bon` → `meilleur` → `le meilleur`. W ćwiczeniach sprawdzamy formy wskazane przez konkretne zadanie.

### `pronunciation` — wymowa

- `targetFr` to tekst, który uczeń widzi i ma powiedzieć.
- `acceptedTranscripts` to opcjonalna niepusta tablica dodatkowych zapisów równoważnych z `targetFr`, np. zapis słowny i cyfrowy tej samej liczby.
- `acceptedIpa` to opcjonalna niepusta tablica dopuszczalnych wymów całej sylaby lub pojedynczego słowa z `targetFr`. Każdy wariant to tekst w IPA, np. `"ty"`. Tego pola używamy wyłącznie w module „Podstawy wymowy”.

Gdy podano `acceptedIpa`, warunkiem zaliczenia jest zgodność rozpoznanych fonemów z jednym z zapisanych wariantów. W tym zadaniu pomijamy `acceptedTranscripts`. W pozostałych zadaniach porównujemy rozpoznany tekst z `targetFr` i `acceptedTranscripts`.

### `translation` — tłumaczenie

`promptPl` to polskie polecenie lub tekst do przetłumaczenia. `answersFr` to niepusta tablica dopuszczalnych odpowiedzi po francusku. Pierwsza pozycja jest odpowiedzią wzorcową pokazywaną przy poprawce. W razie wieloznaczności hasła `promptPl` określa kontekst.

### `listening` — słuchanie

`promptPl` zawiera pytanie albo polecenie po polsku. Treść do odsłuchu podajemy w dokładnie jednym z dwóch pól.

| Pole | Znaczenie |
| --- | --- |
| `textFr` | Pojedyncza wypowiedź po francusku, przeznaczona do odczytania przez TTS. |
| `utterances` | Uporządkowana tablica co najmniej dwóch wypowiedzi. Każda ma `role`, np. `client` lub `serveur`, oraz `textFr` po francusku. Ta sama wartość `role` oznacza tę samą osobę w obrębie dialogu. Dialog obejmuje co najmniej dwie role. |

Oba zapisy treści są dostępne w każdym trybie słuchania.

Po poprawnej odpowiedzi aplikacja pokazuje transkrypcję francuską i dostępne tłumaczenia. Przy tworzeniu lekcji dodaj `textPl` obok każdego `textFr` na slajdzie słuchania lub w wypowiedzi dialogu. W trybie `respond` zapisz odpowiedzi do wyboru po francusku i dodaj ich tłumaczenia w `choices[].textPl`. W trybach `recognize` i `respond` każde zatwierdzenie opcji uruchamia jej odsłuch. Jeśli etykieta jest po polsku, dodaj francuską wypowiedź w `choices[].textFr`. Domyślnie TTS czyta `choices[].text`. W trybie `extract` po zaliczeniu ponownie odtwarza się cała wypowiedź lub dialog. Pole `textPl` jest opcjonalne dla zgodności ze starszymi lekcjami.

| Wartość `mode` | Pola do oceny | Przykład |
| --- | --- | --- |
| `recognize` | `choices` i `correctChoiceId` | Rozpoznaj znaczenie usłyszanego powitania. |
| `extract` | `answers`, niepusta tablica dopuszczalnych odpowiedzi tekstowych. Pierwsza to wzór. | Wpisz godzinę odjazdu, np. `08:00` lub `8:00`. |
| `respond` | `choices` i `correctChoiceId` | Wybierz odpowiedź pasującą do pytania kelnera. |

`choices` zawiera od dwóch opcji wzwyż. Każda opcja ma unikalne w obrębie slajdu `id` oraz `text` w języku właściwym dla zadania. `correctChoiceId` wskazuje dokładnie jedną z opcji.

Jeśli zadanie sprawdza rozumienie ze słuchu, odsłuch umieszczamy przed slajdem pokazującym pełną treść wypowiedzi lub dialogu. Można użyć nowych zdań z poznanym wcześniej słownictwem.

## Zapis odpowiedzi

Tablice odpowiedzi zawierają dopuszczalne warianty, w tym równoważne zapisy liczb i godzin. W tłumaczeniu poprawna pisownia jest częścią odpowiedzi, np. `café`.

Slajdy `translation` i `listening` mogą zawierać `explanationPl`. To krótkie wyjaśnienie po polsku, dostępne po zatwierdzeniu odpowiedzi. Może wskazywać fragment wypowiedzi, który uzasadnia odpowiedź, albo objaśniać użytą konstrukcję.

## Obrazy

Obraz to obiekt z polem `path`, zawierającym ścieżkę względną wobec pliku lekcji. Ścieżka musi wskazywać plik wewnątrz katalogu lekcji. Obraz ma dodatkowo obowiązkowe `altPl` z krótkim polskim opisem, który można wyświetlić w terminalu. Obrazy zewnętrzne mogą też mieć `credit` z informacją o autorze, źródle i licencji zgodną z warunkami użycia.

## Przykład

Przykład pokazuje wszystkie typy slajdów, kilka notatek i fiszek oraz trzy tryby słuchania. Obrazy fiszek są dostarczane razem z JSON-em.

```json
{
  "version": 1,
  "id": "kawiarnia-zamowienie",
  "title": "Zamawiam w kawiarni",
  "objectivePl": "Potrafię zamówić napój i zrozumieć podaną cenę.",
  "slides": [
    {
      "id": "uprzejme-zamowienie",
      "type": "note",
      "title": "Jak uprzejmie zamówić?",
      "blocks": [
        {"type": "text", "text": "Je voudrais… oznacza Chciałbym… lub Chciałabym…"},
        {"type": "list", "items": ["Zacznij od Bonjour.", "Dodaj s’il vous plaît."]},
        {
          "type": "table",
          "headers": ["Francuski", "Polski"],
          "rows": [["un café", "kawa"], ["un thé", "herbata"]]
        }
      ]
    },
    {
      "id": "goracy",
      "type": "flashcard",
      "front": {
        "pl": "gorący",
        "image": {"path": "media/cafe-chaud.jpg", "altPl": "Z filiżanki kawy unosi się para."}
      },
      "back": {
        "fr": "chaud",
        "partOfSpeech": "adjective",
        "forms": {
          "feminine": "chaude",
          "degrees": {"comparative": "plus chaud", "superlative": "le plus chaud"}
        },
        "example": {"fr": "Attention, le café est chaud !", "pl": "Uwaga, kawa jest gorąca!"}
      }
    },
    {
      "id": "rozpoznaj-zamowienie",
      "type": "listening",
      "mode": "recognize",
      "textFr": "Je voudrais un thé chaud.",
      "promptPl": "Co zamawia klient?",
      "choices": [{"id": "coffee", "text": "Gorącą kawę", "textFr": "Un café chaud."}, {"id": "tea", "text": "Gorącą herbatę", "textFr": "Un thé chaud."}],
      "correctChoiceId": "tea",
      "explanationPl": "Un thé to herbata, a chaud oznacza, że ma być gorąca."
    },
    {
      "id": "powiedz-zamowienie",
      "type": "pronunciation",
      "targetFr": "Je voudrais un café."
    },
    {
      "id": "przetlumacz-zamowienie",
      "type": "translation",
      "promptPl": "Chciałbym kawę, proszę.",
      "answersFr": ["Je voudrais un café, s’il vous plaît.", "Un café, s’il vous plaît."],
      "explanationPl": "Je voudrais wprowadza uprzejmą prośbę. Przy zamówieniu wystarczy też nazwa napoju i s’il vous plaît."
    },
    {
      "id": "pytanie-o-cene",
      "type": "note",
      "title": "Jak zapytać o cenę?",
      "blocks": [
        {"type": "text", "text": "Ça coûte combien ? oznacza Ile to kosztuje?"}
      ]
    },
    {
      "id": "euro",
      "type": "flashcard",
      "front": {
        "pl": "euro",
        "image": {"path": "media/euro.jpg", "altPl": "Moneta o nominale jednego euro."}
      },
      "back": {
        "fr": "l’euro",
        "partOfSpeech": "noun",
        "forms": {"plural": "les euros"},
        "example": {"fr": "Le croissant coûte trois euros.", "pl": "Rogalik kosztuje trzy euro."}
      }
    },
    {
      "id": "podaj-cene",
      "type": "listening",
      "mode": "extract",
      "utterances": [
        {"role": "client", "textFr": "Le café, ça coûte combien ?"},
        {"role": "serveur", "textFr": "Ça fait deux euros."}
      ],
      "promptPl": "Ile kosztuje kawa? Wpisz kwotę w euro.",
      "answers": ["2", "2 €", "2 euro"],
      "explanationPl": "Kelner mówi deux euros, czyli dwa euro."
    },
    {
      "id": "odpowiedz-kelnerowi",
      "type": "listening",
      "mode": "respond",
      "textFr": "Vous désirez ?",
      "promptPl": "Wybierz odpowiedź, żeby zamówić herbatę.",
      "choices": [
        {"id": "tea", "text": "Un thé, s’il vous plaît."},
        {"id": "bill", "text": "L’addition, s’il vous plaît."}
      ],
      "correctChoiceId": "tea"
    }
  ]
}
```

Przykład sprawdzania głosek w module wymowy. W zapisie IPA `ty` odpowiada słowu *tu*.

```json
{
  "id": "wymow-tu",
  "type": "pronunciation",
  "targetFr": "tu",
  "acceptedIpa": ["ty"]
}
```

Przykład rozpoznawania głoski ze słuchu w module wymowy.

```json
{
  "id": "rozpoznaj-tu",
  "type": "listening",
  "mode": "recognize",
  "textFr": "tu",
  "promptPl": "Które francuskie słowo słyszysz?",
  "choices": [
    {"id": "tu", "text": "tu"},
    {"id": "tout", "text": "tout"}
  ],
  "correctChoiceId": "tu",
  "explanationPl": "W «tu» słychać francuskie «u». W «tout» słychać «ou»."
}
```
