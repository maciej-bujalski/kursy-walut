# Raport Power BI: instrukcja

Dane do raportu są w `eksport/` (CSV: średnik, przecinek dziesiętny, UTF-8). Odświeżasz je na Macu:
`uv run python -m kursy.eksport`, commit, push; na Windowsie `git pull`.

## 1. Import

Pobierz dane → Tekst/CSV, dla każdego pliku z `eksport/`:

| Plik | Co zawiera | Wiersze (około) |
|---|---|---|
| `waluty.csv` | słownik walut | 6 |
| `kursy.csv` | kurs średni (tabela A), kupno, sprzedaż (tabela C), marża %, dziennie od 2012 r. | 22 600 |
| `sygnal.csv` | dzisiejsze położenie kursu: percentyle 30/90/365 dni, ocena | 6 |
| `prognozy.csv` | prognozy na 7 horyzontów z przedziałami 80% i 95% | 42 |
| `backtest.csv` | metryki backtestu: model × horyzont × waluta | 252 |
| `backtest_prognozy.csv` | każda prognoza z backtestu z rzeczywistym kursem | 76 000 |

W oknie importu: Ogranicznik **Średnik**, Pochodzenie pliku **65001: Unicode (UTF-8)**.
Jeśli liczby wczytają się jako tekst: Przekształć dane → kolumna → Zmień typ → **Używanie ustawień regionalnych** → Liczba dziesiętna, Polski.
Kolumny `data`, `data_prognozy`: typ Data.

## 2. Model

Relacje (jeden do wielu, filtr w jedną stronę) z `waluty[waluta]` do kolumny `waluta` w:
`kursy`, `sygnal`, `prognozy`, `backtest`, `backtest_prognozy`.

Czytelne nazwy horyzontów: Wprowadź dane → tabela `horyzonty` z kolumnami `h` i `horyzont` (1 = 1 dzień, 5 = tydzień, 10 = 2 tygodnie, 21 = miesiąc,
63 = 3 miesiące, 126 = 6 miesięcy, 252 = rok), relacja `horyzonty[h]` → `backtest_prognozy[h]` i `backtest[h]`,
a `horyzont` posortuj według `h` (Narzędzia kolumn → Sortuj według kolumny).

Miary: [`miary.dax`](miary.dax). Motyw: Widok → Motywy → Przeglądaj → [`motyw_ciemny.json`](motyw_ciemny.json) (albo jasny).

## 3. Strony

1. **Kursy:** fragmentator waluty (przyciski) i daty; wykres liniowy `kursy[kurs]` po dacie; karty: Kurs ostatni,
   Zmiana od początku okresu %, Marża średnia %. Drugi wykres: kupno i sprzedaż (bursztyn = sprzedaż, zieleń = kupno), jedna oś Y.
2. **Kiedy wymieniać:** tabela z `sygnal` (waluta, kurs, percentyl_30/90/365, ocena), pasek `pozycja` 0–100
   (wykres słupkowy, oś stała 0–100). Podpis: „Informacja statystyczna, nie porada inwestycyjna”.
3. **Backtest:** macierz wiersze = model, kolumny = `horyzonty[horyzont]`, wartości = Błąd względem naiwnego
   (formatowanie warunkowe: niebieski < 0, bursztyn > 0). Obok: wykres kolumnowy Pokrycie 80% i 95% po horyzoncie z linią stałą 80% i 95%.
   Wniosek do pola tekstowego: żaden model nie był istotnie lepszy od naiwnego (z README).
4. **Prognoza a rzeczywistość:** fragmentatory model i horyzont (pojedynczy wybór, domyślnie naiwny i miesiąc);
   wykres liniowy po `data_docelowa`: `rzeczywisty` i `prognoza`, plus `dolny80` i `gorny80` cienką linią.
   Widać, że prognoza to przesunięty w czasie kurs, a nie przewidywanie zwrotów.

## 4. Na koniec

Zapisz jako `powerbi/kursy_walut.pbix`, zrób zrzuty stron do `powerbi/zrzuty/`, commit i push z Windowsa.
