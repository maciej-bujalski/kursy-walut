"""Stan danych: jak swieze jest kazde zrodlo i czy dane przeszly kontrole jakosci.

Swiezosc licze w dniach roboczych (pn-pt, swiat nie odliczam) wzgledem ostatniego kursu NBP, a nie zegara:
automatyka moze ruszyc przed publikacja tabeli A i wtedy "wczoraj" jest jeszcze w porzadku.
Kazde zrodlo ma swoje dozwolone opoznienie: dane z USA dochodza dzien lub dwa pozniej, a EUR/USD
z FRED (DEXUSEU) jest publikowany raz w tygodniu, w poniedzialek, za poprzedni tydzien.
"""

import numpy as np
import pandas as pd

from kursy.dane import MAKS_PRZERWA_DNI, MAKS_SKOK, ZNANE_SKOKI, potwierdzone_skoki

# klucz -> (opis, wydawca, dozwolone opoznienie w sesjach; None = seria zmienia sie tylko przy decyzjach)
ZRODLA: dict[str, tuple[str, str, int | None]] = {
    "A": ("Kursy średnie (tabela A)", "NBP", 0),
    "C": ("Kupno i sprzedaż (tabela C)", "NBP", 0),
    "NBP_REF": ("Stopa referencyjna NBP", "NBP", None),
    "ECBDFR": ("Stopa depozytowa EBC", "FRED", 3),
    "DFEDTARU": ("Górna granica stopy Fed", "FRED", 3),
    "DFF": ("Efektywna stopa Fed", "FRED", 3),
    "DEXUSEU": ("Euro wobec dolara", "FRED", 7),
    "VIXCLS": ("Strach na rynkach (VIX)", "FRED", 3),
    "SP500": ("Akcje w USA (S&P 500)", "FRED", 3),
    "DCOILBRENTEU": ("Ropa Brent", "FRED", 3),
    "DGS10": ("Rentowność obligacji USA", "FRED", 3),
}


def opoznienie(ostatnia: str | pd.Timestamp, odniesienie: str | pd.Timestamp) -> int:
    """Ile sesji (dni roboczych) minelo od ostatniej obserwacji do dnia odniesienia."""
    od = pd.Timestamp(ostatnia).date() + pd.Timedelta(days=1)
    do = pd.Timestamp(odniesienie).date() + pd.Timedelta(days=1)
    return max(0, int(np.busday_count(od, do)))


def zrodla(a: pd.DataFrame, c: pd.DataFrame, czynniki: dict[str, pd.Series]) -> list[dict]:
    odniesienie = a["data"].max()
    daty = {"A": a["data"], "C": c["data"], **{k: s.index.to_series() for k, s in czynniki.items()}}
    wiersze = []
    for klucz, (opis, wydawca, dozwolone) in ZRODLA.items():
        if klucz not in daty or daty[klucz].empty:
            continue
        d = daty[klucz]
        ostatnia = d.max()
        if dozwolone is None:
            opozn, status = None, "przy zmianach"
        else:
            opozn = opoznienie(ostatnia, odniesienie)
            status = "aktualne" if opozn <= dozwolone else "opóźnione"
        wiersze.append({"klucz": klucz, "opis": opis, "wydawca": wydawca, "od": d.min().date().isoformat(),
                        "ostatnia": ostatnia.date().isoformat(), "wierszy": int(len(d)),
                        "opoznienie": opozn, "dozwolone": dozwolone, "status": status})
    return wiersze


def _proc(x: float) -> str:
    return f"{x * 100:.1f}".replace(".", ",") + "%"


def kontrole(a: pd.DataFrame, c: pd.DataFrame) -> list[dict]:
    """Te same reguly, ktore pilnuja pobierania danych (dane.sprawdz), rozpisane na osobne kontrole."""
    wyniki = []

    def dodaj(kontrola: str, opis: str, problemy: list[str]) -> None:
        reszta = f" (i {len(problemy) - 3} więcej)" if len(problemy) > 3 else ""
        wyniki.append({"kontrola": kontrola, "opis": opis, "wynik": not problemy,
                       "szczegoly": "; ".join(problemy[:3]) + reszta})

    dup = int(a.duplicated(["data", "waluta"]).sum() + c.duplicated(["data", "waluta"]).sum())
    dodaj("duplikaty", "Każdy dzień i waluta tylko raz", [f"{dup} powtórzonych wierszy"] if dup else [])
    niedod = int((a["kurs"] <= 0).sum() + (c[["kupno", "sprzedaz"]] <= 0).any(axis=1).sum())
    dodaj("dodatnie", "Kursy większe od zera", [f"{niedod} wierszy z kursem ≤ 0"] if niedod else [])
    zle = c[c["kupno"] >= c["sprzedaz"]]
    dodaj("kupno_sprzedaz", "Kupno niższe niż sprzedaż (tabela C)",
          [f"{w.waluta}: {w.data.date().isoformat()}" for w in zle.itertuples()])

    skoki, przerwy = [], []
    wyjatki = ZNANE_SKOKI | potwierdzone_skoki(a, c)
    for waluta, g in a.drop_duplicates(["data", "waluta"]).sort_values("data").groupby("waluta"):
        zmiana = g["kurs"].pct_change().abs()
        for i in g.index[zmiana > MAKS_SKOK]:
            dzien = g.loc[i, "data"].date().isoformat()
            if (waluta, dzien) not in wyjatki:
                skoki.append(f"{waluta}: {_proc(zmiana[i])} w dniu {dzien}")
        dni = g["data"].diff().dt.days
        if (dni > MAKS_PRZERWA_DNI).any():
            przerwy.append(f"{waluta}: {int(dni.max())} dni bez notowań")
    dodaj("skoki", f"Dzienna zmiana kursu średniego do {_proc(MAKS_SKOK)} albo potwierdzona w tabeli C", skoki)
    dodaj("przerwy", f"Przerwy w notowaniach do {MAKS_PRZERWA_DNI} dni", przerwy)

    roznica = []
    for waluta in sorted(set(a["waluta"]) | set(c["waluta"])):
        da, dc = set(a.loc[a["waluta"] == waluta, "data"]), set(c.loc[c["waluta"] == waluta, "data"])
        if n := len(da ^ dc):
            roznica.append(f"{waluta}: {n} dni tylko w jednej tabeli")
    dodaj("zgodnosc_dat", "Tabele A i C mają te same dni", roznica)
    return wyniki


def najwiekszy_ruch(a: pd.DataFrame, waluta: str) -> dict:
    """Najwieksza dzienna zmiana kursu w historii: punkt odniesienia dla progu skoku."""
    g = a[a["waluta"] == waluta].sort_values("data").set_index("data")["kurs"]
    zm = g.pct_change().dropna()
    dzien = zm.abs().idxmax()
    return {"waluta": waluta, "data": dzien.date().isoformat(), "zmiana": round(float(zm[dzien]) * 100, 2)}


def analiza(a: pd.DataFrame, c: pd.DataFrame, czynniki: dict[str, pd.Series], waluty: list[str]) -> dict:
    a, c = a[a["waluta"].isin(waluty)], c[c["waluta"].isin(waluty)]
    return {"zrodla": zrodla(a, c, czynniki), "kontrole": kontrole(a, c),
            "ruchy": [najwiekszy_ruch(a, w) for w in waluty if (a["waluta"] == w).sum() > 1]}
