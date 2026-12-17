# Raport Power BI: instrukcja

Dane do raportu są w `eksport/` (CSV: średnik, przecinek dziesiętny, UTF-8). Odświeżasz je na Macu:
`uv run python -m kursy.eksport`, commit, push; na Windowsie `git pull`.

## 1. Import

Pobierz dane → Tekst/CSV, dla każdego pliku z `eksport/`:

| Plik | Co zawiera | Wiersze (około) |
|---|---|---|
| `waluty.csv` | słownik walut | 2 |
| `kursy.csv` | kurs średni (tabela A), kupno, sprzedaż (tabela C), marża %, dziennie od 2012 r. | 7 500 |
| `sygnal.csv` | dzisiejsze położenie kursu: percentyle 30/90/365 dni, ocena | 2 |
| `prognozy.csv` | prognozy na 7 horyzontów z przedziałami 80% i 95% | 14 |
| `backtest.csv` | metryki backtestu: model × horyzont × waluta | 112 |
| `backtest_prognozy.csv` | każda prognoza z backtestu z rzeczywistym kursem | 34 000 |
| `czynniki_efekty.csv` | regresja tygodniowa: efekt typowego ruchu czynnika na kurs (%) z przedziałem 90%, p, R² i korelacje | 10 |
| `czynniki_rozklad.csv` | zmiana kursu z ostatnich 4 tygodni rozłożona na czynniki i resztę | 12 |
| `korelacje.csv` | korelacja krocząca (pół roku) kursu z każdym czynnikiem, punkt co tydzień, 5 lat | 2 500 |
| `decyzje.csv` | reakcja kursu na decyzje RPP, EBC i Fed: dzień 0 i miesiąc po, z p i testem bez 2 skrajnych | 12 |
| `decyzje_sciezki.csv` | średnia ścieżka kursu od 10 sesji przed do 20 po decyzji, z przedziałem 90% | 370 |
| `zmiennosc.csv` | roczna zmienność kursu (EWMA), punkt co tydzień, 5 lat | 500 |
| `kalibracja.csv` | pokrycie i szerokość przedziału 80%: metoda × horyzont × stan rynku | 48 |

W oknie importu: Ogranicznik **Średnik**, Pochodzenie pliku **65001: Unicode (UTF-8)**.
Jeśli liczby wczytają się jako tekst: Przekształć dane → kolumna → Zmień typ → **Używanie ustawień regionalnych** → Liczba dziesiętna, Polski.
Kolumny `data`, `data_prognozy`, `od`, `do`, `ostatnia`: typ Data.

## 2. Model

Relacje (jeden do wielu, filtr w jedną stronę) z `waluty[waluta]` do kolumny `waluta` w:
`kursy`, `sygnal`, `prognozy`, `backtest`, `backtest_prognozy` oraz we wszystkich tabelach analiz
(`czynniki_efekty`, `czynniki_rozklad`, `korelacje`, `decyzje`, `decyzje_sciezki`, `zmiennosc`, `kalibracja`).
Tabele analiz są w układzie długim (jeden wiersz = jedna obserwacja), więc kolumnę `czynnik`, `bank` czy `metoda`
wrzucasz wprost do legendy albo fragmentatora. W `kalibracja` kolumnę `rezim` posortuj według `rezim_kolejnosc`.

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

5. **Co rusza kursem:** wykres słupkowy poziomy `czynniki_efekty[efekt_proc]` po `opis` (sortowanie po wartości
   bezwzględnej), słupki błędów z `efekt_od` i `efekt_do`; karta R² (miara poniżej). Pod spodem wykres wodospadowy
   z `czynniki_rozklad`: kategoria `opis`, wartość `wklad_proc`. Trzeci wykres: liniowy `korelacje[korelacja]`
   po `data`, legenda `czynnik`, linia stała 0. Podpis: „Opis wspólnego ruchu, nie dowód przyczyny”.
6. **Decyzje o stopach:** fragmentator `bank`; wykres liniowy `decyzje_sciezki`: oś X `dzien`, wartości
   `srednia_proc`, `dol_proc`, `gora_proc` (dolna i górna cienką linią przerywaną), legenda `kierunek`
   (niebieski = podwyżka, bursztyn = obniżka), linia pionowa w dniu 0. Obok tabela z `decyzje`
   z formatowaniem warunkowym `p_po` < 0,1. Wniosek: dzień 0 nigdzie nie jest istotny, a jedyny wynik po miesiącu
   (dolar po obniżkach Fed) znika bez marca 2020 r.
7. **Zmienność i przedziały:** wykres liniowy `zmiennosc[zmiennosc_roczna_proc]` po `data` z linią mediany;
   wykres kolumnowy grupowany `kalibracja`: oś X `rezim`, legenda `metoda`, wartość `pokrycie_proc`, fragmentator `h`
   (5 = tydzień, 21 = miesiąc), linia stała 80. Dla tygodnia stały przedział trafia 87–88% w spokoju i 73–74% w nerwach,
   mieszany 82–84% w spokoju i 80% w nerwach (EUR i USD).

## 4. Na koniec

Zapisz jako `powerbi/kursy_walut.pbix`, zrób zrzuty stron do `powerbi/zrzuty/`, commit i push z Windowsa.
