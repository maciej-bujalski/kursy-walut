"""Analizy opisowe: dzien tygodnia, ocena sygnalu na historii i marza z tabeli C."""

import numpy as np
import pandas as pd

from kursy.sygnal import szereg_percentyli

DNI = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek"]


def dni_tygodnia(kurs: pd.Series) -> list[dict]:
    """Srednie odchylenie kursu danego dnia tygodnia od sredniej z tego samego tygodnia (%).

    Porownanie w obrebie tygodnia usuwa trend, zostaje sam efekt dnia.
    """
    df = kurs.to_frame("kurs")
    tydzien = df.index.to_period("W")
    df["odch"] = (df["kurs"] / df.groupby(tydzien)["kurs"].transform("mean") - 1) * 100
    g = df.groupby(df.index.day_of_week)["odch"]
    return [{"dzien": DNI[d], "odchylenie": round(float(g.mean()[d]), 4),
             "blad_sredniej": round(float(g.std()[d] / np.sqrt(g.count()[d])), 4)} for d in range(5)]


def ocena_strategii(kurs: pd.Series, okno: int, prog: float, strona: str, od: str) -> dict:
    """Czy czekanie na "nisko na tle 90 dni" pomagalo w przeszlosci?

    Scenariusz: trzeba wymienic w ciagu `okno` sesji. Strategia: wymien pierwszego dnia,
    w ktorym percentyl 90-dniowy jest <= prog (kupno) albo >= prog (sprzedaz); jesli taki
    dzien nie nadejdzie, wymien ostatniego dnia. Porownanie: wymiana pierwszego dnia okna.
    Wynik: srednia roznica kursu w % (ujemna = taniej) i odsetek okien, w ktorych strategia wygrala.
    """
    p = szereg_percentyli(kurs, 90).to_numpy()
    k = kurs.to_numpy()
    starty = np.where(kurs.index >= pd.Timestamp(od))[0]
    starty = starty[starty + okno <= len(k)]
    roznice = []
    for s in starty:
        sygnaly = p[s:s + okno] <= prog if strona == "kupno" else p[s:s + okno] >= prog
        dzien = s + (int(np.argmax(sygnaly)) if sygnaly.any() else okno - 1)
        roznice.append((k[dzien] / k[s] - 1) * 100)
    r = np.array(roznice)
    lepiej = (r < 0) if strona == "kupno" else (r > 0)
    return {"roznica": round(float(r.mean()), 3), "lepiej": round(float(lepiej.mean()), 3),
            "remis": round(float((r == 0).mean()), 3), "n": int(len(r))}


def marza(c: pd.DataFrame) -> pd.Series:
    """Roznica sprzedaz - kupno w tabeli C jako % kursu sredniego z tych dwoch."""
    return (c["sprzedaz"] - c["kupno"]) / ((c["sprzedaz"] + c["kupno"]) / 2) * 100
