"""Porada "teraz czy wstrzymac sie" dla kupujacego albo sprzedajacego walute, z uzasadnieniem po polsku.

Laczy dwa glosy:
- polozenie kursu na tle ostatnich miesiecy (sygnal.pozycja): drogo czy tanio;
- kierunek z modelu czynnikowego na miesiac (szansa spadku).
Oba za jednym = mocna porada, jeden = "raczej", sprzeczne albo oba neutralne = wymiana czesciami.
"""

import math

# mianownik, dopelniacz, "drogi", "tani" (rodzaj gramatyczny sie rozni)
NAZWY = {"EUR": ("euro", "euro", "drogie", "tanie"), "USD": ("dolar", "dolara", "drogi", "tani")}
STREFA = {"EUR": "strefie euro", "USD": "USA"}
HASLA = {2: ("Teraz to dobry moment na wymianę", "teraz"), 1: ("Raczej teraz", "teraz"),
         0: ("Bez pośpiechu: wymień część teraz, resztę później", "czesciami"),
         -1: ("Raczej wstrzymaj się", "czekaj"), -2: ("Wstrzymaj się na razie", "czekaj")}


def _l(x: float, miejsca: int = 2) -> str:
    return f"{x:.{miejsca}f}".replace(".", ",").replace("-", "−")


def porada(strona: str, kod: str, pozycja: float, p_spadku: float, regula: dict,
           zakres80: tuple[float, float]) -> dict:
    kupno = strona == "kupno"
    nazwa, _, drogi, tani = NAZWY.get(kod, (kod, kod, "drogie", "tanie"))
    # +1 = sprzyja wymianie teraz, -1 = sprzyja czekaniu
    glos_poz = (1 if pozycja <= 35 else -1 if pozycja >= 65 else 0) * (1 if kupno else -1)
    glos_mod = (1 if p_spadku <= 45 else -1 if p_spadku >= 55 else 0) * (1 if kupno else -1)
    suma = glos_poz + glos_mod
    if glos_poz and glos_mod and glos_poz != glos_mod:
        suma = 0
    haslo, poziom = HASLA[suma]

    if pozycja >= 65:
        powod_poz = f"Kurs jest wysoko: {nazwa} jest teraz {drogi} na tle ostatnich miesięcy (położenie {_l(pozycja, 0)}/100)."
    elif pozycja <= 35:
        powod_poz = f"Kurs jest nisko: {nazwa} jest teraz {tani} na tle ostatnich miesięcy (położenie {_l(pozycja, 0)}/100)."
    else:
        powod_poz = f"Kurs jest w typowym miejscu na tle ostatnich miesięcy (położenie {_l(pozycja, 0)}/100)."
    if p_spadku >= 55:
        powod_mod = f"Model rynkowy widzi raczej spadek kursu w ciągu miesiąca (szansa {_l(p_spadku, 0)}%)."
    elif p_spadku <= 45:
        powod_mod = f"Model rynkowy widzi raczej wzrost kursu w ciągu miesiąca (szansa spadku tylko {_l(p_spadku, 0)}%)."
    else:
        powod_mod = f"Model rynkowy nie widzi wyraźnego kierunku na najbliższy miesiąc (szansa spadku {_l(p_spadku, 0)}%)."
    lepiej = regula["roznica"] < 0 if kupno else regula["roznica"] > 0
    powod_hist = (f"Od 2020 r. czekanie według modelu dawało {'kupującemu' if kupno else 'sprzedającemu'} średnio "
                  f"{_l(abs(regula['roznica']))}% {'lepszy' if lepiej else 'gorszy'} kurs niż wymiana od razu "
                  f"(trafne decyzje: {_l(regula['trafnosc'] * 100, 0)}%).")
    powod_zakres = (f"Może się sporo zmienić: za miesiąc kurs w 8 na 10 przypadków mieści się między "
                    f"{_l(zakres80[0], 4)} a {_l(zakres80[1], 4)} zł.")
    return {"strona": strona, "haslo": haslo, "poziom": poziom,
            "powody": [powod_poz, powod_mod, powod_hist, powod_zakres]}


def _kierunek(wklad: float) -> str:
    return "według modelu pcha kurs w górę" if wklad > 0 else "według modelu pcha kurs w dół"


def rynek(kod: str, czynniki: list[dict], ile: int = 4) -> list[str]:
    """Najwazniejsze czynniki jako zdania: co sie dzieje i w ktora strone to pcha kurs."""
    nazwa = NAZWY.get(kod, (kod, kod))[1]
    zdania = []
    for c in czynniki:
        v, cecha = c["wartosc"], c["cecha"]
        if v is None:
            continue
        p = v * 100
        if cecha == "roznica_stop":
            t = (f"Stopy w Polsce są o {_l(abs(v))} pkt proc. {'wyższe' if v >= 0 else 'niższe'} niż w {STREFA.get(kod, 'zagranicy')}")
        elif cecha == "zmiana_roznicy_63":
            t = f"Różnica stóp zmieniła się w kwartale o {_l(v)} pkt proc."
        elif cecha == "vix":
            poziom = math.exp(v)
            stan = "jest nerwowo" if poziom > 22 else "panuje spokój" if poziom < 15 else "nastroje są przeciętne"
            t = f"Na światowych rynkach {stan} (VIX {_l(poziom, 1)})"
        elif cecha == "zmiana_vix_21":
            t = f"Niepokój na rynkach {'wzrósł' if v > 0 else 'spadł'} w miesiącu (VIX {_l(p, 0)}%)"
        elif cecha.startswith("ped_"):
            okres = {"5": "tygodniu", "21": "miesiącu", "63": "kwartale", "252": "roku"}[cecha[4:]]
            t = f"Kurs {nazwa} {'wzrósł' if v > 0 else 'spadł'} o {_l(abs(p), 1)}% w ostatnim {okres}"
        elif cecha.startswith("odchylenie_"):
            okres = "kwartału" if cecha.endswith("63") else "roku"
            t = f"Kurs jest {_l(abs(p), 1)}% {'powyżej' if v > 0 else 'poniżej'} średniej z {okres}"
        elif cecha == "zmiennosc_21":
            t = f"Kurs zmienia się średnio o {_l(p, 2)}% dziennie"
        elif cecha == "ropa_21":
            t = f"Ropa {'podrożała' if v > 0 else 'potaniała'} o {_l(abs(p), 1)}% w miesiącu"
        elif cecha == "eurusd_21":
            t = f"Euro {'umocniło' if v > 0 else 'osłabiło'} się wobec dolara o {_l(abs(p), 1)}% w miesiącu"
        elif cecha == "obligacje_usa_21":
            t = f"Rentowność obligacji USA {'wzrosła' if v > 0 else 'spadła'} o {_l(abs(v))} pkt proc. w miesiącu"
        elif cecha == "eurpln_21":
            t = f"Złoty {'osłabił' if v > 0 else 'umocnił'} się wobec euro o {_l(abs(p), 1)}% w miesiącu"
        else:
            continue
        zdania.append(f"{t}: to {_kierunek(c['wklad'])}.")
        if len(zdania) == ile:
            break
    return zdania
