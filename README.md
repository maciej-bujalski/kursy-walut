# Kursy walut: kiedy wymieniać

Aplikacja, która codziennie pobiera kursy z Narodowego Banku Polskiego i odpowiada na dwa pytania:

1. **Czy dzisiejszy kurs jest wysoko czy nisko** na tle ostatnich 30, 90 i 365 dni?
2. **Gdzie kurs może być za tydzień, miesiąc, rok**, z uczciwym przedziałem niepewności i oceną, ile prognozy były warte w przeszłości.

Działa w przeglądarce i jako aplikacja z ikoną na iPhonie, iPadzie, Macu, Windowsie i Androidzie (PWA), także bez internetu.
Nie ma serwera: dane i prognozy liczy co dzień GitHub Actions, a strona leży na GitHub Pages.

**Aplikacja:** https://maciej-bujalski.github.io/kursy-walut/

> Informacja statystyczna, nie porada inwestycyjna.

![Kurs, rozkład kursu z ostatniego roku i porady](docs/hero.jpg)

## Co jest w środku

| Obszar | Co pokazuje projekt |
|---|---|
| Inżynieria danych | przyrostowe pobieranie tabel A i C z API NBP (kawałki po 93 dni, ponawianie przy błędach), historia od 2012 r. w CSV, kontrola jakości (duplikaty, luki, skoki kursu, kupno < sprzedaż), harmonogram w GitHub Actions, wdrożenie na Pages, **monitoring świeżości 11 źródeł** z progiem opóźnienia dla każdego |
| Analiza danych | położenie kursu (percentyle, rozkład z roku), odchylenie od średnich, marża kantoru NBP, efekt dnia tygodnia, ocena „czy czekanie na niski kurs pomagało”, **wpływ czynników rynkowych** (regresja z błędami Neweya-Westa, rozkład zmiany kursu, korelacje kroczące, scenariusze), **reakcja na decyzje RPP, EBC i Fed** (badanie zdarzeń z testem odporności), **zmienność EWMA i kalibracja przedziałów wg warunków na rynku** |
| Modelowanie | 8 modeli prognoz (w tym 2 na 15 czynnikach rynkowych), backtest z przesuwanym punktem startu, test Diebolda-Mariano z poprawką Neweya-Westa, kalibracja przedziałów niepewności, **szansa dotknięcia progu kursu** (symulacja historyczna skalowana zmiennością, sprawdzona na danych sprzed każdego dnia) |
| Monitoring modelu | dziennik porad i prognoz: każda porada i przedział zapisane z kursem i rozliczone po terminie na prawdziwych danych, nie tylko w backteście; powiadomienia na telefon (ntfy) o zmianie porady i przekroczeniu progu |
| Aplikacja | statyczna PWA (Vite + TypeScript), wykresy SVG bez bibliotek, ciemny i jasny motyw, układ na telefon, tablet i komputer (na telefonie przyklejony pasek sekcji), tryb offline, instalacja z ikoną |
| Power BI | `uv run python -m kursy.eksport`: 13 tabel CSV (kursy, prognozy, backtest, czynniki, decyzje, zmienność) i instrukcja raportu |

## Waluty

EUR i USD względem złotego.
Kolejną walutę dodaje się w [`src/kursy/konfiguracja.py`](src/kursy/konfiguracja.py) i stopę jej banku centralnego
w [`src/kursy/czynniki.py`](src/kursy/czynniki.py).

## Przegląd kursu

Pierwsza sekcja po poradzie: duży wykres kursu średniego z wypełnionym polem pod linią, za miesiąc, 3 miesiące,
pół roku, rok, 5 lat albo od 2012 r., z kursem z danego dnia po najechaniu albo dotknięciu. Pod nim liczby okresu: zmiana, najniższy i najwyższy kurs z datami,
średnia, położenie dzisiejszego kursu, dni wzrostu i spadku, największy dzienny ruch, zmienność w skali roku.
Obok ostatnie 10 sesji z kupnem i sprzedażą i 12 miesięcy (średnia, zakres, zmiana). Funkcje: [`przeglad.ts`](web/src/przeglad.ts).

<img src="docs/przeglad.jpg" width="320" alt="Przegląd kursu na telefonie">

## Porada na dziś

Dla kupującego i sprzedającego aplikacja łączy dwa głosy: położenie kursu na tle ostatnich miesięcy i kierunek
z modelu czynnikowego na miesiąc. Oba za wymianą: „Teraz to dobry moment na wymianę”; oba przeciw: „Wstrzymaj się na razie”;
jeden: „Raczej teraz” / „Raczej wstrzymaj się”; sprzeczne: „Bez pośpiechu: wymień część teraz, resztę później”.
Pod poradą są powody, wynik podpowiedzi w przeszłości, zakres, w którym kurs zwykle jest za miesiąc,
i sekcja „Co mówi rynek” (najsilniejsze czynniki opisane zdaniami).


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

Średnio wychodzi minimalnie taniej, ale różnice to ułamki procenta, mniejsze niż marża kantoru NBP (ok. 2%),
a strategia częściej przegrywa lub remisuje, niż wygrywa. Wskaźnik opisuje więc położenie kursu, a nie przewiduje jego ruchu.


## Co rusza kursem

Jak kurs złotego zwykle zmienia się razem z rynkami światowymi: EUR/USD, akcje w USA (S&P 500), indeks strachu VIX,
ropa Brent i rentowność 10-letnich obligacji USA (dane FRED). Kod: [`kursy.wplyw`](src/kursy/wplyw.py).

- **Zmiany tygodniowe** (5 sesji), liczone każdego dnia. Dzienne zmiany zaniżają związek, bo fixing NBP jest przed
  zamknięciem rynków w USA. Tygodnie liczone tylko co 5 sesji dawały wyniki zależne od dnia tygodnia,
  od którego zaczyna się siatka (R² dla EUR skakało między 0,15 a 0,25). Na oknach nakładających się wynik jest stabilny,
  a niepewność liczę metodą Neweya-Westa.
- **Regresja** z ostatnich 3 lat (756 sesji): wpływ typowego tygodniowego ruchu każdego czynnika na kurs, z przedziałem 90%.
- **Rozkład ostatnich 4 tygodni** (wykres wodospadowy): ile zmiany kursu tłumaczą ruchy czynników, a ile zostaje
  na sprawy, których te czynniki nie obejmują.
- **Korelacja krocząca** (pół roku): czy związek jest stały.
- **Scenariusz**: suwaki „co jeśli w tym tygodniu”, wynik z przedziałem 80% z rozrzutu reszt regresji.

Wyniki (3 lata do 16 grudnia 2026):

| | EUR/PLN | USD/PLN |
|---|---|---|
| Część tygodniowych wahań tłumaczona przez czynniki (R²) | 20% | 67% |
| Typowy ruch EUR/USD (±0,9%) | −0,08% (p = 0,04) | −0,89% (p < 0,001) |
| Typowy ruch S&P 500 (±2,0%) | −0,13% (p = 0,005) | −0,18% (p = 0,001) |
| Typowy ruch VIX (±3,8 pkt) | +0,11% (p = 0,10) | +0,05% (p = 0,42) |

Kurs dolara w złotych to w dwóch trzecich historia EUR/USD. Euro w złotych reaguje głównie na nastroje na rynkach:
spadek akcji w USA oznacza słabszego złotego. Korelacja z S&P 500 w półrocznych oknach wahała się jednak
od −0,65 do +0,12, więc związek nie jest stały. To opis wspólnego ruchu, a nie przyczyna ani prognoza.

![Co rusza kursem: rozkład zmiany i wpływ czynników](docs/wplyw.jpg)
![Scenariusz co jeśli](docs/scenariusz.jpg)

## Decyzje o stopach procentowych

Badanie zdarzeń ([`kursy.wydarzenia`](src/kursy/wydarzenia.py)): każda zmiana stóp RPP, EBC i Fed od 2012 r.
(dane: archiwum NBP, FRED). Dla każdej liczę ścieżkę kursu od 10 sesji przed do 20 sesji po pierwszym fixingu NBP,
który mógł uwzględnić decyzję. RPP i Fed ogłaszają decyzje po fixingu, a EBC w czwartek o 14:15,
choć stopa obowiązuje od środy za tydzień. Wykresy pokazują średnią ścieżkę po podwyżkach i obniżkach z przedziałem 90%.

| Kurs | Bank | Decyzje | Ile | W dniu decyzji | Po 20 sesjach |
|---|---|---|---|---|---|
| EUR/PLN | RPP | podwyżki | 12 | −0,10% (p = 0,64) | +0,56% (p = 0,56) |
| EUR/PLN | RPP | obniżki | 22 | +0,09% (p = 0,55) | +0,20% (p = 0,57) |
| EUR/PLN | EBC | podwyżki | 12 | −0,06% (p = 0,42) | +0,07% (p = 0,88) |
| EUR/PLN | EBC | obniżki | 14 | +0,02% (p = 0,85) | −0,35% (p = 0,26) |
| USD/PLN | Fed | podwyżki | 21 | −0,20% (p = 0,26) | +0,15% (p = 0,85) |
| USD/PLN | Fed | obniżki | 11 | −0,03% (p = 0,88) | +1,98% (p = 0,045) |

W dniu decyzji kurs prawie się nie rusza, a żadna reakcja nie jest istotna. Rynek wycenia decyzje wcześniej,
więc liczy się zaskoczenie, a nie sama zmiana. Jedyny istotny wynik (dolar po obniżkach Fed) ciągną dwie nadzwyczajne
obniżki z marca 2020 r. (+7,2% i +6,4%). Bez nich zostaje +0,90% (p = 0,16). Aplikacja sama robi ten test odporności
dla każdego istotnego wyniku.

![Kurs przed i po decyzjach RPP, EBC i Fed](docs/decyzje.jpg)

## Zmienność rynku i kalibracja przedziałów

[`kursy.zmiennosc`](src/kursy/zmiennosc.py) liczy zmienność kursu metodą EWMA (RiskMetrics, λ = 0,94)
i sprawdza na backteście od 2020 r., czy przedział 80% trafia w 80% przypadków także wtedy, gdy rynek jest spokojny
albo nerwowy. Okres spokojny, przeciętny albo nerwowy to tercyl dzisiejszej zmienności na tle historii do danego dnia.
Porównuję trzy przedziały dla prognozy naiwnej:

- **stały**: rozrzut zmian z całej historii, obecny w prognozach;
- **skalowany**: filtrowana symulacja historyczna, czyli zmiany z historii podzielone przez zmienność z ich dnia startu
  i pomnożone przez dzisiejszą;
- **mieszany**: to samo, ale skala to połowa bieżącej i połowa średniej zmienności. Zmienność wraca do średniej.

Jak często kurs mieścił się w przedziale 80% (prognoza na tydzień):

| Waluta | Warunki | Stały | Skalowany | Mieszany |
|---|---|---|---|---|
| EUR | spokojnie | 88% | 80% | 84% |
| EUR | przeciętnie | 83% | 85% | 80% |
| EUR | nerwowo | 74% | 88% | 80% |
| USD | spokojnie | 87% | 76% | 82% |
| USD | przeciętnie | 81% | 82% | 80% |
| USD | nerwowo | 73% | 91% | 80% |

Stały przedział jest za szeroki, gdy jest spokojnie, a za wąski, gdy jest nerwowo. Skalowany przesadza w drugą stronę.
Mieszany trafia w 80–84% w każdych warunkach i jest średnio węższy (EUR: 1,75% wobec 1,85% kursu).
Na miesiąc żadna metoda nie wygrywa wyraźnie: mieszany ma mniejsze różnice między okresami, ale w sumie trafia
rzadziej (EUR 77%, USD 74%). Wagę 0,5 wybrałem po obejrzeniu tych wyników, więc to dopasowanie, a nie niezależny test.
Prognozy zostają więc na przedziale stałym. Od 16 grudnia 2026 r. monitoring na żywo zapisuje obok niego przedział mieszany
(kolumny `d80m`, `g80m` w `dane/dziennik_prognoz.csv`), a aplikacja pokazuje pokrycie obu na nowych danych.

![Zmienność rynku i kalibracja przedziałów](docs/zmiennosc.jpg)

## Prognozy i backtest

Modele (wszystkie na logarytmie kursu):

- **naiwny**: kurs za h dni = kurs dziś (błądzenie losowe), punkt odniesienia;
- **dryf**: przedłużenie średniego ruchu z ostatniego roku;
- **średnia z 21 dni**;
- **powrót do średniej**: AR(1) wokół średniej z 3 lat;
- **ETS**: wygładzanie wykładnicze Holta z tłumionym trendem (statsmodels);
- **kombinacja**: średnia z modelu naiwnego, AR(1) i ETS;
- **czynniki: regresja liniowa** i **czynniki: gradient boosting**: przewidują zmianę kursu z 15 zmiennych (niżej).

Przedziały niepewności 80% i 95% pochodzą z empirycznego rozkładu zmian kursu w h dni z całej historii
(od 2012 r., w backteście: do dnia prognozy), bez założenia rozkładu normalnego.

**Backtest:** 301 punktów startu co 5 sesji od 2 stycznia 2020 do 8 grudnia 2025, te same dla każdego modelu,
horyzontu i waluty (ostatni punkt jest rok przed końcem danych, żeby dało się sprawdzić prognozę roczną).
W punkcie startu model widzi tylko dane do tego dnia.

Średnio dla EUR i USD; wiersz modelu naiwnego to MAPE, pozostałe to zmiana błędu MAE względem naiwnego (minus = lepiej):

| Model | 1 dzień | tydzień | 2 tygodnie | miesiąc | 3 miesiące | 6 miesięcy | rok |
|---|---|---|---|---|---|---|---|
| Naiwny (kurs jak dziś), MAPE | 0,39% | 0,87% | 1,28% | 1,89% | 2,97% | 3,57% | 5,48% |
| Dryf z ostatniego roku | +0,2% | +1,1% | +2,3% | +2,8% | +8,6% | +22,7% | +46,8% |
| Średnia z 21 dni | +182,8% | +53,0% | +24,1% | +9,0% | −0,3% | +1,3% | +2,0% |
| Powrót do średniej (AR(1)) | +0,1% | +2,2% | +3,0% | +7,0% | +24,1% | +43,8% | +28,5% |
| Wygładzanie wykładnicze (ETS) | 0,0% | +0,3% | +0,6% | +0,8% | +0,5% | +0,8% | +0,4% |
| Kombinacja modeli | −0,2% | +0,3% | +0,3% | +0,8% | +4,9% | +9,5% | +6,0% |
| Czynniki: regresja liniowa | +0,7% | +3,2% | +4,4% | +5,0% | +5,7% | +9,3% | +28,3% |
| Czynniki: gradient boosting | +2,9% | +4,3% | +8,4% | +10,6% | +14,4% | +19,1% | +16,9% |

**Wniosek:** żaden model nie był istotnie lepszy od naiwnego (test Diebolda-Mariano, p < 0,05) dla żadnej waluty
i żadnego horyzontu, także modele z czynnikami rynkowymi. To znany wynik w ekonomii (zagadka Meese'a i Rogoffa):
kursy walut zachowują się prawie jak błądzenie losowe. Najważniejszą informacją prognozy jest więc **zakres**,
w którym kurs zwykle się porusza; środek prognozy pochodzi z modelu czynnikowego, bo pokazuje, w którą stronę pchają kurs czynniki.

## Czynniki i wskazanie „teraz czy za miesiąc”

Modele czynnikowe uczą się zależności zmiany kursu od zmiennych, które ekonomicznie mogą na nią wpływać
(źródła: FRED i archiwum stóp NBP, pobierane codziennie):

- różnica stóp procentowych: stopa referencyjna NBP minus stopa depozytowa EBC (dla EUR) albo stopa Fed (dla USD);
- strach na rynkach (VIX) i jego zmiana, ropa Brent, kurs euro do dolara, rentowność 10-letnich obligacji USA;
- ruch samego kursu (tydzień, miesiąc, kwartał, rok), odchylenie od średnich, zmienność, ruch EUR/PLN.

W dniu prognozy model zna tylko dane opublikowane wcześniej: dane dzienne z USA z poprzedniego dnia, miesięczne
dopiero po dwóch miesiącach. Uczy się na nowo co miesiąc (regresja) albo co kwartał (gradient boosting).

Wskazanie w aplikacji: kupujący czeka miesiąc, gdy regresja przewiduje spadek kursu, sprzedający, gdy przewiduje wzrost.
Ta reguła sprawdzona na 1735 dniach od 2020 r. (zmiana kursu względem wymiany od razu, średnio):

| Waluta | Trafność kierunku na miesiąc | Błąd względem naiwnego | Kupujący: reguła | Sprzedający: reguła | Zawsze czekać miesiąc |
|---|---|---|---|---|---|
| EUR | 58% | +8,1% | −0,14% | +0,20% | +0,07% |
| USD | 51% | +2,0% | +0,03% | +0,09% | +0,12% |

Dla kupującego minus to taniej, dla sprzedającego plus to więcej złotych. Najlepiej wypada EUR (58% trafnych kierunków,
średnio 0,14% taniej), ale ta trafność nie jest istotnie wyższa od 50% (p = 0,08) po uwzględnieniu nakładania się prognoz.
Dla USD (50% trafnych kierunków) reguła wypada gorzej niż proste „zawsze czekaj” albo „kup od razu”. Wskazanie to jedna z przesłanek,
a aplikacja pokazuje, które czynniki dziś najmocniej przesuwają prognozę.

Kalibracja przedziałów (jak często kurs rzeczywiście w nich był, średnio dla EUR i USD):

| | 1 dzień | tydzień | 2 tygodnie | miesiąc | 3 miesiące | 6 miesięcy | rok |
|---|---|---|---|---|---|---|---|
| przedział 80% | 78% | 80% | 78% | 76% | 81% | 80% | 73% |
| przedział 95% | 94% | 95% | 95% | 94% | 92% | 94% | 91% |

Do pół roku przedziały trzymają poziom. Dla roku są trochę za wąskie: nawet od 2012 r. to tylko kilkanaście
niezależnych lat, a okres 2020–2025 był wyjątkowo zmienny. Pierwsza wersja brała zmiany tylko z ostatnich 5 lat
i dla roku dawała 65% zamiast 80% (liczone wtedy dla sześciu walut); całą historię wybrałem na podstawie tego porównania (na tych samych punktach backtestu),
więc to wynik dopasowany do tego okresu, a nie niezależny test.


## Ile to kosztuje

Kalkulator: wpisujesz kwotę w walucie i stronę (kupuję albo sprzedaję). Dziś liczy po kursie sprzedaży albo kupna
z tabeli C NBP, a za miesiąc pokazuje zakres 80% i środek prognozy, przesunięte o tę samą zmianę co kurs średni.
Do tego zdanie, ile w typowym najgorszym i najlepszym scenariuszu daje czekanie. Można wpisać marżę swojego kantoru
(o ile procent jego kurs jest gorszy od średniego NBP); puste pole oznacza kurs z tabeli C. Kwota, strona i marża zapamiętują się na urządzeniu.

**Plan w 4 częściach** (co tydzień) z wynikiem na historii od 2020 r. (1741 przypadków): wymiana całej kwoty jednego dnia
w 5% najgorszych przypadków wychodziła o tyle gorzej od średniego kursu z tych 16 sesji, a w 4 częściach o tyle:

| Waluta | Strona | Jednego dnia | W 4 częściach |
|---|---|---|---|
| EUR | kupno | 1,21% | 0,24% |
| EUR | sprzedaż | 1,25% | 0,23% |
| USD | kupno | 2,40% | 0,41% |
| USD | sprzedaż | 2,45% | 0,42% |

Średnio obie metody wychodzą tak samo (różnica do 0,03%): części nie poprawiają kursu, tylko chronią przed złym dniem.

![Kalkulator z marżą i plan w częściach](docs/koszt.jpg)

## Dziennik porad i powiadomienia

Przy każdej budowie porada dla kupującego i sprzedającego trafia do `dane/dziennik_porad.csv` razem z kursem.
Po 21 sesjach jest rozliczana: „wstrzymaj się” jest trafne, gdy kupującemu kurs potem spadł (sprzedającemu wzrósł),
„teraz” odwrotnie, a „wymień część teraz” nie jest oceniane. Aplikacja pokazuje bilans trafnych porad i ostatnie wpisy.
Dziennik prowadzony jest od 11 grudnia 2026 r., więc pierwsze rozliczenia pojawią się w połowie stycznia 2027 r.

Powiadomienia: po budowie [`kursy.powiadomienia`](src/kursy/powiadomienia.py) porównuje dwa ostatnie dni dziennika
i wysyła wiadomość przez [ntfy](https://ntfy.sh), gdy porada się zmieniła albo kurs przekroczył próg z [`alerty.json`](alerty.json)
(np. `"kupno_ponizej": 4.40`). Wiadomość idzie raz na dzień danych. Temat ntfy jest w sekrecie repozytorium `NTFY_TEMAT`;
bez sekretu krok niczego nie wysyła.

**Monitoring prognoz na żywo** ([`kursy.monitoring`](src/kursy/monitoring.py)): prognozy na dzień, tydzień i miesiąc
trafiają codziennie do `dane/dziennik_prognoz.csv`, zanim znany jest wynik. Po upływie horyzontu aplikacja pokazuje,
jak często kurs zmieścił się w przedziale 80% i 95% (obok pokrycia z backtestu) oraz średni błąd modelu i prognozy naiwnej.
Backtest liczony jest na historii, którą znał autor modelu; ten dziennik sprawdza model na danych naprawdę nowych.
Prowadzony od 15 grudnia 2026 r.

Bez żadnej konfiguracji działają **progi w aplikacji** (sekcja „Mój próg kursu”): wpisujesz kurs, przy którym chcesz
kupić albo sprzedać, a aplikacja przy otwarciu pokazuje, ile brakuje, i komunikat na górze, gdy kurs dojdzie do progu.
Progi zapisują się w przeglądarce, osobno na każdym urządzeniu.

Przy każdym progu aplikacja podaje **szansę, że kurs go dotknie** w tydzień, miesiąc i 3 miesiące
([`progi.ts`](web/src/progi.ts)). Każdą drogę kursu z historii od 2012 r. przykłada do dzisiejszego kursu,
po przeskalowaniu do dzisiejszej zmienności (ta sama zmienność mieszana co w sekcji „Zmienność rynku”), bez średniego trendu.
Sprawdzenie od grudnia 2017 r., co tydzień, progi 0,5–3% poniżej i powyżej kursu, tylko z danych sprzed danego dnia
(`uv run python -m kursy.szansa_progu`):

| Horyzont | EUR: przewidywana | EUR: faktyczna | USD: przewidywana | USD: faktyczna |
|---|---|---|---|---|
| tydzień | 9,9% | 9,8% | 22,5% | 22,9% |
| miesiąc | 28,3% | 27,4% | 48,9% | 48,9% |
| 3 miesiące | 46,9% | 46,1% | 66,2% | 67,6% |

Bez skalowania zmiennością szansa była nieco zawyżona (EUR na miesiąc: 31% przy faktycznych 27%) i nie zależała
od stanu rynku: 31% zarówno w spokojnych okresach (faktycznie 21%), jak i w nerwowych (faktycznie 39%).
Po skalowaniu: 25% przy 21% w spokojnych i 36% przy 39% w nerwowych.

Działa to też w drugą stronę: nad progami jest podpowiedź, do jakiego kursu w ciągu miesiąca kurs dojdzie z szansą
około 50% (kwantyl najniższych albo najwyższych punktów tych samych dróg), z przyciskiem, który wpisuje go jako próg.

<img src="docs/prog.jpg" width="320" alt="Mój próg kursu z szansą dotknięcia progu i podpowiedzią, na telefonie">

Nagłówek mówi, kiedy będą następne kursy, i ostrzega, gdy w danych brakuje sesji (np. aplikacja otwarta offline).
Kalendarz sesji NBP pomija weekendy i polskie święta, także ruchome (Wielkanoc liczona algorytmem Meeusa) i Wigilię
od 2025 r. ([`kalendarz.ts`](web/src/kalendarz.ts)).

## Stan danych

Sekcja „Skąd są dane” pokazuje dla każdego z 11 źródeł (NBP i FRED) datę ostatniej obserwacji i opóźnienie
w dniach roboczych względem ostatniego kursu NBP, z dozwolonym progiem dla każdego źródła. Dane z USA dochodzą
dzień lub dwa później, a kurs euro do dolara (DEXUSEU) FRED publikuje raz w tygodniu, więc ma próg 7 dni.
Pod tabelą jest 6 kontroli jakości: duplikaty, kursy dodatnie, kupno niższe niż sprzedaż, dzienne skoki do 5%,
przerwy do 10 dni i te same dni w tabelach A i C. Pierwsze pięć zatrzymuje też automatyczną aktualizację.
Moduł: `src/kursy/stan_danych.py`, wynik w `index.json` (`stan_danych`).

<img src="docs/zrodla.jpg" width="320" alt="Sekcja Skąd są dane na telefonie">

## Dane

Kursy średnie (tabela A) i kupna/sprzedaży (tabela C) z [API NBP](https://api.nbp.pl). Historia od 2 stycznia 2012 r.
Kontrola jakości oznacza prawdziwe zdarzenia rynkowe jako wyjątki: uwolnienie franka 15 stycznia 2015 r.
i spadek korony norweskiej w marcu 2020 r.

## Jak to działa

```
API NBP ──> kursy.dane ──> dane/kursy_a.csv, dane/kursy_c.csv (historia w repo)
FRED, NBP ─> kursy.czynniki ──> dane/czynniki.csv (stopy, VIX, ropa, dolar, S&P 500, obligacje)
                  │
                  └─ kontrola jakości: błąd = czerwony przebieg w Actions
kursy.budowa ──> web/public/dane/*.json (sygnał, prognozy, backtest, analizy, stan danych)
             ├─> dane/dziennik_porad.csv ──> kursy.powiadomienia ──> ntfy (telefon)
             └─> dane/dziennik_prognoz.csv (prognozy na żywo, rozliczane po terminie)
web/ (Vite) ──> web/dist ──> GitHub Pages
```

Workflow [`aktualizacja`](.github/workflows/aktualizacja.yml) uruchamia się w dni robocze pięć razy, od wczesnego
popołudnia do wieczora, bo GitHub potrafi opóźnić zaplanowane przebiegi o kilka godzin. Workflow [`testy`](.github/workflows/testy.yml) sprawdza każdy push.

Service worker najpierw pyta sieć, a bez połączenia oddaje ostatnią zapisaną wersję, więc aplikacja otwiera się też offline.
Czcionki (Bricolage Grotesque i IBM Plex Sans) są w paczce aplikacji, bez zapytań do zewnętrznych serwerów.

## Uruchomienie

```bash
uv sync
uv run pytest                      # testy Pythona
uv run python -m kursy.dane        # dociągnięcie nowych kursów
uv run python -m kursy.czynniki    # stopy procentowe, VIX, ropa, dolar
uv run python -m kursy.budowa      # prognozy, backtest, JSON dla aplikacji (ok. 4 min)
uv run python -m kursy.eksport     # CSV do Power BI w eksport/
uv run python -m kursy.szansa_progu  # sprawdzenie szansy dotknięcia progu na historii

cd web
npm install
npm test                           # testy aplikacji (Vitest)
npm run dev                        # podgląd na http://localhost:5173
```

## Power BI

`uv run python -m kursy.eksport` zapisuje do `eksport/` (średnik, przecinek dziesiętny, UTF-8):
`kursy.csv` (kurs średni, kupno, sprzedaż, marża dziennie), `sygnal.csv`, `prognozy.csv`, `backtest.csv`
(metryki) i `backtest_prognozy.csv` (każda prognoza z backtestu z rzeczywistym kursem, do wykresu „prognoza a rzeczywistość”).
Do tego tabele analiz z aplikacji w układzie długim: `czynniki_efekty.csv`, `czynniki_rozklad.csv`, `korelacje.csv`,
`decyzje.csv`, `decyzje_sciezki.csv`, `zmiennosc.csv` i `kalibracja.csv`.
Instrukcja raportu, miary DAX i motywy: [`powerbi/`](powerbi/INSTRUKCJA.md).

## Instalacja jako aplikacja

Adres: https://maciej-bujalski.github.io/kursy-walut/ (na komputerze w aplikacji jest kod QR, który otwiera ją na telefonie).

- **iPhone, iPad:** Safari, Udostępnij, „Do ekranu początkowego”.
- **Mac:** Safari, Plik, „Dodaj do Docka”; w Chrome ikona instalacji w pasku adresu.
- **Windows:** Edge lub Chrome, „Zainstaluj stronę jako aplikację” (w Chrome i Edge działa też przycisk w aplikacji).
- **Android:** Chrome, menu, „Dodaj do ekranu głównego”.

Aplikacja sama rozpoznaje urządzenie i pokazuje właściwą instrukcję na górze listy. Po pierwszym otwarciu działa bez internetu
(service worker trzyma stronę i dane obu walut). Ustawienia są zapisywane osobno na każdym urządzeniu.

## Na telefonie

<img src="docs/telefon.jpg" width="320" alt="Widok na telefonie">

## Utrzymanie

Aplikacja nie ma serwera ani płatnych usług, więc nie ma czego wyłączyć za brak opłat. Co może się zepsuć i co wtedy:

- **Automatyczna aktualizacja nie ruszy** (awaria GitHuba, zmiana API NBP): aplikacja dalej działa na ostatnich danych
  i w nagłówku pokazuje ostrzeżenie, że brakuje sesji. GitHub wysyła wtedy mail o nieudanym przebiegu.
- **Prawdziwy krach kursu** (ponad 5% w jeden dzień): kontrola skoku przepuszcza go, jeśli ten sam ruch widać
  w drugiej tabeli NBP (A i C), więc aktualizacja nie stanie. Skok tylko w jednej tabeli nadal zatrzymuje publikację.
- **Stare wersje akcji GitHub**: Dependabot raz w miesiącu proponuje aktualizację ([`dependabot.yml`](.github/dependabot.yml)).
- **Wyłączenie harmonogramu**: GitHub wyłącza zaplanowane przebiegi w repozytoriach bez zmian przez 60 dni;
  tu bot zapisuje dane w każdy dzień roboczy, więc repozytorium jest stale aktywne.
- **Telefon**: aplikacja dodana do ekranu początkowego trzyma stronę i dane w pamięci urządzenia i odświeża je przy
  otwarciu. Usunięcie danych przeglądarki kasuje tylko ustawienia (progi, kwotę, motyw), nie samą aplikację.
