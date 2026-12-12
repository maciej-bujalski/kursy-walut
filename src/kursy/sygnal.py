"""Wskaznik "kiedy wymieniac": gdzie jest dzisiejszy kurs na tle ostatnich 30, 90 i 365 dni.

To opis polozenia kursu, nie przewidywanie: "nisko na tle 90 dni" znaczy tylko tyle,
ze w wiekszosci sesji z ostatnich 90 dni kurs byl wyzszy niz dzis.
"""

import numpy as np
import pandas as pd

OKNA = (30, 90, 365)  # dni kalendarzowe
WAGI = {30: 0.25, 90: 0.5, 365: 0.25}  # 90 dni najwazniejsze: kwartal to typowy horyzont planowania wymiany
PROGI = [(20, "nisko"), (40, "raczej_nisko"), (60, "przecietnie"), (80, "raczej_wysoko"), (101, "wysoko")]


def _okno(s: pd.Series, dni: int) -> pd.Series:
    """Sesje z ostatnich `dni` dni kalendarzowych przed ostatnia sesja (bez niej)."""
    koniec = s.index[-1]
    return s[(s.index > koniec - pd.Timedelta(days=dni)) & (s.index < koniec)]


def percentyl(s: pd.Series, dni: int) -> float:
    """Odsetek sesji z okna, w ktorych kurs byl nizszy niz dzis (0 = najnizej, 100 = najwyzej)."""
    okno = _okno(s, dni)
    return float((okno < s.iloc[-1]).mean() * 100) if len(okno) else 50.0


def ocena(pozycja: float) -> str:
    return next(nazwa for prog, nazwa in PROGI if pozycja < prog)


def sygnal(s: pd.Series) -> dict:
    dzis = float(s.iloc[-1])
    okna = {}
    for dni in OKNA:
        okno = _okno(s, dni)
        srednia = float(okno.mean())
        okna[str(dni)] = {
            "percentyl": round(percentyl(s, dni), 1),
            "srednia": round(srednia, 4),
            "min": float(okno.min()),
            "max": float(okno.max()),
            "odchylenie": round((dzis / srednia - 1) * 100, 2),  # % od sredniej z okna
        }
    pozycja = sum(WAGI[d] * okna[str(d)]["percentyl"] for d in OKNA)
    return {"kurs": dzis, "data": s.index[-1].date().isoformat(), "okna": okna,
            "pozycja": round(pozycja, 1), "ocena": ocena(pozycja)}


def szereg_percentyli(s: pd.Series, dni: int = 90) -> pd.Series:
    """Percentyl kazdego dnia liczony tylko z danych do tego dnia (do oceny sygnalu w przeszlosci)."""
    wartosci = s.to_numpy()
    daty = s.index.to_numpy()
    poczatek = np.searchsorted(daty, daty - np.timedelta64(dni, "D"), side="right")
    wynik = np.full(len(s), np.nan)
    for i in range(len(s)):
        okno = wartosci[poczatek[i]:i]
        if len(okno):
            wynik[i] = (okno < wartosci[i]).mean() * 100
    return pd.Series(wynik, index=s.index)
