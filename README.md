# Kursy walut: kiedy wymieniać

Aplikacja, która codziennie pobiera kursy z Narodowego Banku Polskiego i odpowiada na dwa pytania:

1. **Czy dzisiejszy kurs jest wysoko czy nisko** na tle ostatnich 30, 90 i 365 dni?
2. **Gdzie kurs może być za tydzień, miesiąc, rok**, z uczciwym przedziałem niepewności i oceną, ile prognozy były warte w przeszłości.

Działa w przeglądarce i jako aplikacja z ikoną na iPhonie, iPadzie i Macu (PWA), także bez internetu.
Nie ma serwera: dane i prognozy liczy co dzień GitHub Actions, a strona leży na GitHub Pages.

**Aplikacja:** https://maciej-bujalski.github.io/kursy-walut/

> Informacja statystyczna, nie porada inwestycyjna.

![Kiedy wymieniać](docs/sygnal.jpg)

## Co jest w środku

| Obszar | Co pokazuje projekt |
|---|---|
| Inżynieria danych | przyrostowe pobieranie tabel A i C z API NBP (kawałki po 93 dni, ponawianie przy błędach), historia od 2012 r. w CSV, kontrola jakości (duplikaty, luki, skoki kursu, kupno < sprzedaż), harmonogram w GitHub Actions, wdrożenie na Pages |
| Analiza danych | położenie kursu (percentyle), odchylenie od średnich, marża kantoru NBP, efekt dnia tygodnia, ocena „czy czekanie na niski kurs pomagało” |
| Modelowanie | 6 modeli prognoz, backtest z przesuwanym punktem startu, test Diebolda-Mariano z poprawką Neweya-Westa, kalibracja przedziałów niepewności |
| Aplikacja | statyczna PWA (Vite + TypeScript), wykresy SVG bez bibliotek, ciemny i jasny motyw, układ na telefon, tablet i komputer, tryb offline |
| Power BI | `uv run python -m kursy.eksport`: tabele CSV gotowe do raportu |

## Waluty

EUR, USD, CHF, GBP, CZK i NOK względem złotego. Kolejną walutę dodaje się jedną linijką w
[`src/kursy/konfiguracja.py`](src/kursy/konfiguracja.py) (musi być w tabelach A i C NBP).

## Wskaźnik „kiedy wymieniać”

Dla każdego okresu (30, 90, 365 dni) liczony jest percentyl: w ilu sesjach kurs był niższy niż dziś.
Średnia ważona (90 dni liczy się podwójnie) daje położenie 0–100 i jedną z pięciu ocen: od „nisko” do „wysoko”.
Aplikacja opisuje to z obu stron: kupujący walutę płaci dziś drożej lub taniej niż zwykle, sprzedający dostaje więcej lub mniej.

Czy czekanie na „nisko” pomagało? Scenariusz: trzeba kupić walutę w ciągu 21 sesji; strategia kupuje pierwszego
dnia z percentylem 90-dniowym ≤ 20, a jeśli taki dzień nie nadejdzie, ostatniego dnia. Porównanie z zakupem od razu,
1736 okien od 2020 r.:

| Waluta | Średnia różnica kursu | Okna, w których strategia była lepsza |
|---|---|---|
| EUR | −0,08% | 47% |
| USD | −0,03% | 44% |
| CHF | −0,04% | 44% |
| GBP | −0,21% | 48% |
| CZK | +0,15% | 36% |
| NOK | −0,11% | 42% |

Średnio wychodzi minimalnie taniej (poza CZK), ale różnice to ułamki procenta, mniejsze niż marża kantoru NBP (ok. 2%),
a strategia częściej przegrywa lub remisuje, niż wygrywa. Wskaźnik opisuje więc położenie kursu, a nie przewiduje jego ruchu.

![Analizy historyczne](docs/analizy.jpg)

## Prognozy i backtest

Modele (wszystkie na logarytmie kursu):

- **naiwny**: kurs za h dni = kurs dziś (błądzenie losowe), punkt odniesienia;
- **dryf**: przedłużenie średniego ruchu z ostatniego roku;
- **średnia z 21 dni**;
- **powrót do średniej**: AR(1) wokół średniej z 3 lat;
- **ETS**: wygładzanie wykładnicze Holta z tłumionym trendem (statsmodels);
- **kombinacja**: średnia z modelu naiwnego, AR(1) i ETS.

Przedziały niepewności 80% i 95% pochodzą z empirycznego rozkładu zmian kursu w h dni z całej historii
(od 2012 r., w backteście: do dnia prognozy), bez założenia rozkładu normalnego.

**Backtest:** 301 punktów startu co 5 sesji od 2 stycznia 2020 do 8 grudnia 2025, te same dla każdego modelu,
horyzontu i waluty (ostatni punkt jest rok przed końcem danych, żeby dało się sprawdzić prognozę roczną).
W punkcie startu model widzi tylko dane do tego dnia.

Średnio dla 6 walut; wiersz modelu naiwnego to MAPE, pozostałe to zmiana błędu MAE względem naiwnego (minus = lepiej):

| Model | 1 dzień | tydzień | 2 tygodnie | miesiąc | 3 miesiące | 6 miesięcy | rok |
|---|---|---|---|---|---|---|---|
| Naiwny (kurs jak dziś), MAPE | 0,39% | 0,84% | 1,20% | 1,74% | 2,70% | 3,35% | 5,44% |
| Dryf z ostatniego roku | +0,3% | +1,0% | +1,7% | +3,7% | +8,1% | +22,4% | +40,9% |
| Średnia z 21 dni | +167,0% | +48,6% | +23,2% | +11,1% | +1,0% | +3,4% | +2,0% |
| Powrót do średniej (AR(1)) | +0,1% | +2,3% | +4,9% | +9,1% | +24,4% | +36,9% | +19,7% |
| Wygładzanie wykładnicze (ETS) | +0,4% | +1,0% | +1,0% | +1,1% | +1,2% | +1,1% | +1,2% |
| Kombinacja modeli | −0,1% | +0,4% | +0,7% | +1,2% | +4,1% | +6,0% | +2,7% |

**Wniosek:** żaden model nie był istotnie lepszy od naiwnego (test Diebolda-Mariano, p < 0,05) dla żadnej waluty
i żadnego horyzontu. To znany wynik w ekonomii (zagadka Meese'a i Rogoffa): kursy walut zachowują się prawie jak
błądzenie losowe. Aplikacja wyciąga z tego wniosek: model inny niż naiwny pokazuje tylko wtedy, gdy w backteście
był istotnie lepszy, a główną informacją prognozy jest **zakres**, w którym kurs zwykle się porusza.

Kalibracja przedziałów (jak często kurs rzeczywiście w nich był, średnio dla 6 walut):

| | 1 dzień | tydzień | 2 tygodnie | miesiąc | 3 miesiące | 6 miesięcy | rok |
|---|---|---|---|---|---|---|---|
| przedział 80% | 77% | 80% | 79% | 78% | 79% | 80% | 74% |
| przedział 95% | 94% | 95% | 95% | 94% | 94% | 94% | 88% |

Do pół roku przedziały trzymają poziom. Dla roku są trochę za wąskie: nawet od 2012 r. to tylko kilkanaście
niezależnych lat, a okres 2020–2025 był wyjątkowo zmienny. Pierwsza wersja brała zmiany tylko z ostatnich 5 lat
i dla roku dawała 65% zamiast 80%; całą historię wybrałem na podstawie tego porównania (na tych samych punktach backtestu),
więc to wynik dopasowany do tego okresu, a nie niezależny test.

![Prognoza na rok](docs/prognoza.jpg)
![Backtest w aplikacji, jasny motyw](docs/jasny.jpg)

## Jak to działa

```
API NBP ──> kursy.dane ──> dane/kursy_a.csv, dane/kursy_c.csv (historia w repo)
                  │
                  └─ kontrola jakości: błąd = czerwony przebieg w Actions
kursy.budowa ──> web/public/dane/*.json (sygnał, prognozy, backtest, analizy)
web/ (Vite) ──> web/dist ──> GitHub Pages
```

Workflow [`aktualizacja`](.github/workflows/aktualizacja.yml) uruchamia się w dni robocze po publikacji tabel NBP
(i drugi raz po południu, gdyby NBP się spóźnił). Workflow [`testy`](.github/workflows/testy.yml) sprawdza każdy push.

Service worker najpierw pyta sieć, a bez połączenia oddaje ostatnią zapisaną wersję, więc aplikacja otwiera się też offline.
Czcionki (IBM Plex) są w paczce aplikacji, bez zapytań do zewnętrznych serwerów.

## Uruchomienie

```bash
uv sync
uv run pytest                      # testy Pythona
uv run python -m kursy.dane        # dociągnięcie nowych kursów
uv run python -m kursy.budowa      # prognozy, backtest, JSON dla aplikacji (ok. 30 s)
uv run python -m kursy.eksport     # CSV do Power BI w eksport/

cd web
npm install
npm test                           # testy aplikacji (Vitest)
npm run dev                        # podgląd na http://localhost:5173
```

## Instalacja jako aplikacja

- **iPhone, iPad:** Safari, Udostępnij, „Do ekranu początkowego”.
- **Mac:** Safari, Plik, „Dodaj do Docka”.

## Na telefonie

<img src="docs/telefon.jpg" width="320" alt="Widok na telefonie">

## Power BI

`uv run python -m kursy.eksport` zapisuje do `eksport/` (średnik, przecinek dziesiętny, UTF-8):
`kursy.csv` (kurs średni, kupno, sprzedaż, marża dziennie), `sygnal.csv`, `prognozy.csv`, `backtest.csv`
(metryki) i `backtest_prognozy.csv` (każda prognoza z backtestu z rzeczywistym kursem, do wykresu „prognoza a rzeczywistość”).
Instrukcja raportu, miary DAX i motywy: [`powerbi/`](powerbi/INSTRUKCJA.md).

## Dane

Kursy średnie (tabela A) i kupna/sprzedaży (tabela C) z [API NBP](https://api.nbp.pl). Historia od 2 stycznia 2012 r.
Kontrola jakości oznacza prawdziwe zdarzenia rynkowe jako wyjątki: uwolnienie franka 15 stycznia 2015 r.
i spadek korony norweskiej w marcu 2020 r.
