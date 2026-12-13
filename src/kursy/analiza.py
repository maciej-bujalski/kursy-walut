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


def ocena_reguly(kurs: pd.Series, prognoza: pd.Series, h: int, strona: str, od: str) -> dict:
    """Regula "teraz czy za h sesji" wedlug prognozy modelu, sprawdzona na historii.

    Kupujacy: jesli model przewiduje spadek kursu, czeka h sesji, inaczej kupuje od razu.
    Sprzedajacy: czeka, gdy model przewiduje wzrost. Wynik wzgledem wymiany od razu:
    roznica (% kursu, dla kupujacego ujemna = taniej), trafnosc decyzji i jak czesto regula kazala czekac.
    Dla porownania: wynik reguly "zawsze czekaj" (to pokazuje, ile dal sam trend w tym okresie).
    """
    k = kurs.to_numpy()
    p = prognoza.reindex(kurs.index).to_numpy()
    starty = [i for i in np.where(kurs.index >= pd.Timestamp(od))[0] if i + h < len(k) and not np.isnan(p[i])]
    zmiana = np.array([(k[i + h] / k[i] - 1) * 100 for i in starty])
    czekaj = np.array([p[i] < 0 if strona == "kupno" else p[i] > 0 for i in starty])
    roznica = np.where(czekaj, zmiana, 0.0)
    korzystne_czekanie = zmiana < 0 if strona == "kupno" else zmiana > 0
    return {"roznica": round(float(roznica.mean()), 3),
            "trafnosc": round(float((czekaj == korzystne_czekanie).mean()), 3),
            "czekanie": round(float(czekaj.mean()), 3),
            "zawsze_czekaj": round(float(zmiana.mean()), 3),
            "n": int(len(starty))}


def ocena_czesci(kurs: pd.Series, czesci: int, co: int, strona: str, od: str) -> dict:
    """Wymiana w `czesci` rownych czesciach co `co` sesji kontra cala kwota pierwszego dnia.

    Obie wersje porownane ze srednim kursem z tego samego okresu (ile "trafiles w zly dzien").
    Wynik w % kursu; "najgorsze" to 5% najgorszych przypadkow dla danej strony (dodatnie = gorzej:
    kupujacy przeplaca, sprzedajacy dostaje mniej).
    """
    k = kurs.to_numpy()
    dl = co * (czesci - 1)
    starty = [s for s in np.where(kurs.index >= pd.Timestamp(od))[0] if s + dl < len(k)]
    jedn, czes = [], []
    for s in starty:
        srednia = k[s:s + dl + 1].mean()
        jedn.append((k[s] / srednia - 1) * 100)
        czes.append((k[s:s + dl + 1:co].mean() / srednia - 1) * 100)
    jedn, czes = np.array(jedn), np.array(czes)
    znak = 1 if strona == "kupno" else -1
    return {"srednio_jednorazowo": round(float(jedn.mean()), 3), "srednio_czesciami": round(float(czes.mean()), 3),
            "najgorsze_jednorazowo": round(float(np.percentile(znak * jedn, 95)), 3),
            "najgorsze_czesciami": round(float(np.percentile(znak * czes, 95)), 3),
            "czesci": czesci, "co": co, "n": int(len(starty))}
