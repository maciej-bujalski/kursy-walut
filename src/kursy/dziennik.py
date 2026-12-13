"""Dziennik porad: co aplikacja radzila danego dnia i czy po miesiacu okazalo sie to trafne.

Wpis powstaje przy kazdej budowie (jeden na dzien danych, walute i strone; pozniejszy przebieg z tego
samego dnia nadpisuje wczesniejszy). Rozliczenie po h sesjach:
- kupujacy: "czekaj" trafne, gdy kurs spadl; "teraz" trafne, gdy kurs wzrosl;
- sprzedajacy odwrotnie; "czesciami" nie jest oceniane (to celowo brak zdania).
"""

from pathlib import Path

import pandas as pd

PLIK = "dziennik_porad.csv"
KOLUMNY = ["data", "waluta", "strona", "poziom", "haslo", "kurs", "p_spadku"]


def wczytaj(katalog: Path) -> pd.DataFrame:
    p = Path(katalog) / PLIK
    if not p.exists():
        return pd.DataFrame(columns=KOLUMNY)
    return pd.read_csv(p, dtype={"data": str})


def dopisz(katalog: Path, data: str, waluta: str, porady: list[dict], kurs: float, p_spadku: float) -> None:
    d = wczytaj(katalog)
    nowe = pd.DataFrame([{"data": data, "waluta": waluta, "strona": p["strona"], "poziom": p["poziom"],
                          "haslo": p["haslo"], "kurs": kurs, "p_spadku": p_spadku} for p in porady])
    klucz = ["data", "waluta", "strona"]
    if len(d):
        d = d.merge(nowe[klucz], on=klucz, how="left", indicator=True)
        d = d[d["_merge"] == "left_only"].drop(columns="_merge")
        d = pd.concat([d, nowe], ignore_index=True)
    else:
        d = nowe
    d.sort_values(klucz).to_csv(Path(katalog) / PLIK, index=False)


def _trafna(strona: str, poziom: str, zmiana: float) -> bool | None:
    if poziom == "czesciami" or zmiana == 0:
        return None
    czekanie_lepsze = zmiana < 0 if strona == "kupno" else zmiana > 0
    return czekanie_lepsze if poziom == "czekaj" else not czekanie_lepsze


def rozlicz(d: pd.DataFrame, kurs: pd.Series, waluta: str, h: int = 21, ile: int = 40) -> tuple[list[dict], dict]:
    """Wpisy jednej waluty (najnowsze pierwsze, najwyzej `ile`) z wynikiem po h sesjach i podsumowanie."""
    w = d[d["waluta"] == waluta].sort_values(["data", "strona"], ascending=False)
    indeks = {dt.date().isoformat(): i for i, dt in enumerate(kurs.index)}
    wpisy, ocenione, trafne, czeka = [], 0, 0, 0
    for r in w.itertuples():
        i = indeks.get(r.data)
        kurs_po = zmiana = trafna = None
        if i is not None and i + h < len(kurs):
            kurs_po = round(float(kurs.iloc[i + h]), 4)
            zmiana = round((kurs_po / r.kurs - 1) * 100, 2)
            trafna = _trafna(r.strona, r.poziom, zmiana)
            if trafna is not None:
                ocenione += 1
                trafne += int(trafna)
        elif r.poziom != "czesciami":
            czeka += 1
        wpisy.append({"data": r.data, "strona": r.strona, "poziom": r.poziom, "haslo": r.haslo,
                      "kurs": round(float(r.kurs), 4), "kurs_po": kurs_po, "zmiana": zmiana, "trafna": trafna})
    return wpisy[:ile], {"ocenione": ocenione, "trafne": trafne, "czeka": czeka}
