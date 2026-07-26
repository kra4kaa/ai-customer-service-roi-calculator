# Projekt 12 - Kalkulator opłacalności wdrożenia AI w firmie

## Autorzy projektu

Imię i nazwisko: ............................................................

## Temat

**Ocena opłacalności wdrożenia narzędzia AI do automatyzacji obsługi klienta.**

## Cel biznesowy

Celem projektu jest przygotowanie prostej aplikacji decyzyjnej dla menedżera. Aplikacja pomaga ocenić, czy wdrożenie AI w obsłudze klienta ma sens ekonomiczny oraz czy rekomendowana decyzja to wdrożenie, pilotaż czy odrzucenie projektu.

Projekt koncentruje się na stronie biznesowej wdrożenia AI: kosztach, korzyściach, ryzykach, progu opłacalności i rekomendacji dla zarządu.

## Co robi aplikacja

Aplikacja Streamlit pozwala zmieniać założenia scenariusza bazowego i natychmiast pokazuje:

- ROI w pierwszym roku,
- miesięczny wynik netto,
- okres zwrotu inwestycji,
- próg automatyzacji wymagany do opłacalności,
- status decyzji: `WDRAŻAĆ`, `PILOTAŻ` albo `ODRZUCIĆ`,
- krótką interpretację wyniku,
- porównanie scenariuszy: pesymistycznego, bazowego i optymistycznego,
- analizę wrażliwości,
- dynamiczną macierz ryzyka,
- symulację Monte Carlo,
- eksport krótkiego raportu do pliku DOCX.

Scenariusz bazowy pochodzi z parametrów wpisanych w panelu bocznym. Scenariusz pesymistyczny i optymistyczny są wyliczane automatycznie z tego samego punktu odniesienia.

## Struktura projektu

```text
projekt_12_ai_roi_v5/
├── README.md
├── requirements.txt
├── run_app.bat
├── run_tests.bat
├── app/
│   └── app.py
├── data/
│   └── scenarios.csv
├── src/
│   ├── __init__.py
│   ├── reporting.py
│   └── roi.py
└── tests/
    └── test_roi.py
```

## Szybkie uruchomienie na Windows

Najprostszy sposób:

```bat
run_app.bat
```

Plik `run_app.bat` automatycznie:

1. tworzy lokalne środowisko `.venv`, jeśli go jeszcze nie ma,
2. instaluje zależności tylko wtedy, gdy zmienił się `requirements.txt`,
3. uruchamia aplikację Streamlit.

Jeśli zależności są już zainstalowane i chcesz od razu uruchomić aplikację:

```bat
run_app.bat --skip-install
```

Testy:

```bat
run_tests.bat
```

## Uruchomienie ręczne

```bash
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app/app.py
```

Testy ręcznie:

```bash
.\.venv\Scripts\python.exe -m pytest
```

## Dane i scenariusze

Dane są syntetyczne, ale interpretowalne biznesowo. Użytkownik wpisuje jeden scenariusz bazowy, a aplikacja wylicza z niego:

- scenariusz pesymistyczny,
- scenariusz bazowy,
- scenariusz optymistyczny.

Każdy scenariusz obejmuje liczbę zapytań, koszt pracy, poziom automatyzacji, jakość odpowiedzi AI, koszty wdrożenia, koszty utrzymania, koszt błędów, dodatkową konwersję i ryzyko opóźnienia projektu.

## Metryki

Metryki biznesowe:

- ROI w pierwszym roku,
- miesięczny wynik netto,
- okres zwrotu inwestycji,
- próg opłacalności automatyzacji,
- prawdopodobieństwo dodatniego ROI w symulacji Monte Carlo.

Metryki techniczno-operacyjne:

- poziom automatyzacji,
- jakość automatycznego rozwiązania,
- odsetek błędnych odpowiedzi AI,
- liczba aktywnych miesięcy działania w pierwszym roku,
- koszt monitoringu i utrzymania.

## Ryzyka

Aplikacja buduje dynamiczną macierz ryzyka na podstawie aktualnych parametrów. Oceniane są m.in.:

- niska automatyzacja,
- koszt błędów AI,
- opóźnienie projektu,
- koszty monitoringu,
- niska jakość odpowiedzi.

Każde ryzyko ma kod, prawdopodobieństwo, wpływ, poziom ryzyka i krótkie działanie menedżerskie.

## Raport DOCX

Przycisk `Pobierz raport DOCX` tworzy krótki raport z aktualnych wyników aplikacji. W raporcie znajdują się najważniejsze metryki, założenia bazowe, porównanie scenariuszy, macierz ryzyka, wykresy oraz podsumowanie Monte Carlo.

## Testy

Testy w `tests/test_roi.py` sprawdzają:

- podstawowe obliczenia ROI,
- scenariusz nieopłacalny,
- próg opłacalności,
- automatyczne warianty scenariusza bazowego,
- analizę wrażliwości,
- skróconą tabelę scenariuszy,
- dynamiczną macierz ryzyka,
- wyniki Monte Carlo,
- generowanie pliku DOCX,
- kompilację pliku aplikacji.

## Rekomendacja menedżerska

Dla domyślnego scenariusza bazowego rekomendowana jest decyzja pilotażowa. Projekt ma dodatni potencjał ekonomiczny, ale wynik zależy od realnego poziomu automatyzacji, jakości odpowiedzi AI, kosztu błędów i możliwego opóźnienia wdrożenia.

Rekomendacja dla zarządu:

1. rozpocząć pilotaż dla najczęstszych i najmniej ryzykownych zapytań,
2. mierzyć realny ROI przez 2-3 miesiące,
3. monitorować jakość odpowiedzi, eskalacje i koszt błędów,
4. rozszerzać wdrożenie tylko wtedy, gdy wyniki pozostaną stabilne.
