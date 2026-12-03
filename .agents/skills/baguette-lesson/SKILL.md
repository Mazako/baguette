---
name: baguette-lesson
description: Przygotuj lub zaktualizuj lekcję francuskiego A1 dla Baguette. Stosuj do planowania slajdów, recenzji w osobnych kontekstach i zapisu zatwierdzonej lekcji JSON wraz z materiałami.
---

# Tworzenie lekcji Baguette

Odszukaj katalog projektu zawierający `docs/syllabus.md`. Przeczytaj syllabus, `docs/lesson-format.md`, część „Tworzenie lekcji w Codexie” z `docs/baguette-spec.md` i rejestr `docs/lesson-progress.md`. Sprawdź zapisane lekcje w `lessons/`, szczególnie te, których treść ma już znać uczeń. Jeśli użytkownik nie wskazał lekcji, wybierz pierwszą brakującą z syllabusa.

Zaplanuj obszerny zestaw fiszek. Zbierz francuskie słownictwo z całej lekcji, także z przykładów na odwrotach kart, dialogów, poleceń i odpowiedzi. Każde nowe słowo lub stały zwrot powinno mieć fiszkę. Sprawdź, które hasła mają już kartę w poprzednich lekcjach. W przykładach korzystaj ze znanego lub właśnie wprowadzanego słownictwa.

## Plan i pierwsza recenzja

1. Rozpisz po polsku cel i kolejność slajdów. Wskaż nowe słowa, zwroty, wymowę lub gramatykę, przykłady z życia i to, co sprawdzi każde ćwiczenie. Uwzględnij, że uczeń zaczyna od zera. Dla głównego zagadnienia lekcji zaplanuj osobny slajd teoretyczny przed ćwiczeniem, które wymaga zastosowania reguły. Wyjaśnij po polsku, na czym polega dane zjawisko, i pokaż na przetłumaczonym przykładzie, jak uczeń może je rozpoznać.
2. Przekaż plan do niezależnej recenzji w nowym kontekście. Użyj subagenta bez historii bieżącej rozmowy i daj mu plan, zakres lekcji oraz zwięzły opis wcześniejszego materiału. Poproś, by jako nauczyciel francuskiego dla polskojęzycznych początkujących ocenił poprawność języka, poziom, kolejność materiału i zgodność z celem. Jeśli osobny kontekst jest niedostępny, zgłoś blokadę przed przedstawieniem planu jako zrecenzowanego.
3. Uwzględnij poprawki i przedstaw użytkownikowi plan tekstowy wraz z decyzjami wymagającymi jego oceny. W odpowiedzi na czacie pokaż pełną treść każdego planowanego slajdu typu `note` w kolejności lekcji. Podaj numer slajdu, tytuł i wszystkie bloki tak, jak przeczyta je uczeń, wraz z przykładami i tłumaczeniami. W podsumowaniu tej fazy zamieść listę „Nowe fiszki” i wymień każde planowane nowe hasło po francusku z polskim znaczeniem. Daj mu możliwość zgłoszenia uwag przed przejściem do JSON-a.

## Lekcja i druga recenzja

1. Opracuj JSON zgodny z aktualnym formatem i przygotuj materiały w katalogu tymczasowym. Zweryfikuj online przydatne źródła. Ilustracje możesz wygenerować lub dobrać z sieci na licencji pozwalającej na użycie w kursie. Przy cudzym materiale zapisz wymagane informacje o autorze, źródle i licencji w `credit`. Podaj źródła przy podsumowaniu roboczej lekcji.
2. Przy pierwszym wprowadzeniu przymiotnika pokaż formę męską i żeńską. Na każdej fiszce przymiotnikowej wypełnij `back.forms.feminine`, również gdy obie formy mają identyczną pisownię. Stosuj `textFr` lub `utterances` w słuchaniu zgodnie z formatem. W zadaniach mówionych stosuj `acceptedIpa` wyłącznie dla wybranych krótkich prób z modułu „Podstawy wymowy”.
3. Przekaż drugiemu recenzentowi, również w nowym kontekście, uzgodniony plan, JSON, materiały i źródła. Poproś o sprawdzenie poprawności francuskiego, tłumaczeń, naturalności przykładów, wariantów odpowiedzi, poprawności wzorców IPA, jeśli występują, oraz tego, czy zadania ze słuchu wymagają odsłuchu. Porównaj słownictwo gotowej lekcji z listą fiszek i uzupełnij karty dla nowych słów dodanych podczas pisania przykładów. Popraw merytoryczne problemy ustalone w recenzji. Sprawdź parsowanie JSON-a, zgodność pól z formatem, unikalność identyfikatorów, klucz odpowiedzi i istnienie plików zasobów.
4. Przedstaw wersję gotową do zapisu i poczekaj na akceptację użytkownika dla tej wersji. Po zmianie wpływającej na treść lub odpowiedzi ponów właściwą recenzję i przedstaw zaktualizowaną wersję do akceptacji.

## Zapis

Po akceptacji zapisz `lesson.json` i jego obrazy w `lessons/<moduł>/<lekcja>/`, zgodnie z numeracją i układem z dokumentacji. Zachowaj stabilny identyfikator istniejącej lekcji przy aktualizacji. Upewnij się, że po przeniesieniu JSON się parsuje, a ścieżki względne prowadzą do obrazów. Dodaj albo zaktualizuj wpis w `docs/lesson-progress.md` dopiero po skutecznym zapisie. Raportuj użytkownikowi ścieżkę do gotowej lekcji.
