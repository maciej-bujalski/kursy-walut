"""Przechowywanie historii kursow w CSV, przyrostowa aktualizacja i kontrola jakosci danych.

Pliki: dane/kursy_a.csv (data, waluta, kurs) i dane/kursy_c.csv (data, waluta, kupno, sprzedaz).
CSV, bo to kilka tysiecy wierszy na walute: czytelne w diffach gita i prosto wczytac w Power BI.
"""

from datetime import date, timedelta
from pathlib import Path
from typing import Callable

import pandas as pd

from kursy import nbp
from kursy.konfiguracja import POCZATEK, WALUTY

KOLUMNY = {"a": ["data", "waluta", "kurs"], "c": ["data", "waluta", "kupno", "sprzedaz"]}
MAKS_SKOK = 0.05  # dzienna zmiana kursu sredniego powyzej 5% jest podejrzana (CHF 15.01.2015: ok. 16%)
MAKS_PRZERWA_DNI = 10  # najdluzsza normalna przerwa to swieta na przelomie roku


def sciezka(katalog: Path, typ: str) -> Path:
    return Path(katalog) / f"kursy_{typ}.csv"


def wczytaj(katalog: Path, typ: str) -> pd.DataFrame:
    plik = sciezka(katalog, typ)
    if not plik.exists():
        return pd.DataFrame(columns=KOLUMNY[typ]).astype({"data": "datetime64[ns]"})
    return pd.read_csv(plik, parse_dates=["data"])


def scal(stare: pd.DataFrame, nowe: pd.DataFrame) -> pd.DataFrame:
    """Laczy historie z nowymi wierszami; przy tej samej dacie i walucie wygrywa nowszy odczyt."""
    czesci = [d for d in (stare, nowe) if not d.empty]
    if not czesci:
        return stare
    df = pd.concat(czesci, ignore_index=True)
    df = df.drop_duplicates(["data", "waluta"], keep="last")
    return df.sort_values(["waluta", "data"]).reset_index(drop=True)


def sprawdz(df: pd.DataFrame, wyjatki: set[tuple[str, str]] | None = None) -> list[str]:
    """Zwraca liste problemow z danymi (pusta = dane w porzadku)."""
    wyjatki = wyjatki or set()
    problemy = []
    duplikaty = df.duplicated(["data", "waluta"]).sum()
    if duplikaty:
        problemy.append(f"{duplikaty} duplikat(y) daty i waluty")
    wartosci = [k for k in ("kurs", "kupno", "sprzedaz") if k in df]
    if (df[wartosci] <= 0).any().any():
        problemy.append("niedodatni kurs")
    if {"kupno", "sprzedaz"} <= set(df.columns) and (df["kupno"] >= df["sprzedaz"]).any():
        problemy.append("kupno nie nizsze niz sprzedaz")
    glowna = wartosci[0]
    for waluta, grupa in df.drop_duplicates(["data", "waluta"]).sort_values("data").groupby("waluta"):
        grupa = grupa[grupa[glowna] > 0]
        zmiana = grupa[glowna].pct_change().abs()
        for i in grupa.index[zmiana > MAKS_SKOK]:
            dzien = grupa.loc[i, "data"].date().isoformat()
            if (waluta, dzien) not in wyjatki:
                problemy.append(f"{waluta}: skok {zmiana[i]:.1%} w dniu {dzien}")
        przerwy = grupa["data"].diff().dt.days
        if (przerwy > MAKS_PRZERWA_DNI).any():
            problemy.append(f"{waluta}: przerwa {int(przerwy.max())} dni w notowaniach")
    return problemy


def _srodek(df: pd.DataFrame) -> pd.Series:
    return df["kurs"] if "kurs" in df else (df["kupno"] + df["sprzedaz"]) / 2


def potwierdzone_skoki(df: pd.DataFrame, inna: pd.DataFrame, dni: int = 4) -> set[tuple[str, str]]:
    """Skoki z `df`, ktore widac tez w drugiej tabeli NBP: to prawdziwy ruch rynku, a nie blad danych.

    Tabela C ma inna godzine publikacji niz A, wiec ten sam ruch bywa w niej dzien wczesniej albo pozniej:
    szukam w `inna` zmiany w te sama strone, o co najmniej polowe progu, w ciagu `dni` dni kalendarzowych.
    Dzieki temu prawdziwy krach nie zatrzyma aktualizacji na zawsze, a pomylka w jednej tabeli nadal tak."""
    def zmiany(d: pd.DataFrame) -> pd.DataFrame:
        d = d.drop_duplicates(["data", "waluta"]).sort_values("data").assign(srodek=_srodek)
        d["zmiana"] = d.groupby("waluta")["srodek"].pct_change()
        return d.dropna(subset=["zmiana"])

    z, w = zmiany(df), zmiany(inna)
    wynik = set()
    for r in z[z["zmiana"].abs() > MAKS_SKOK].itertuples():
        druga = w[(w["waluta"] == r.waluta) & ((w["data"] - r.data).abs() <= pd.Timedelta(days=dni))]
        if ((druga["zmiana"] * r.zmiana > 0) & (druga["zmiana"].abs() > MAKS_SKOK / 2)).any():
            wynik.add((r.waluta, r.data.date().isoformat()))
    return wynik


# Prawdziwe, znane zdarzenia rynkowe: nie traktujemy ich jak bledu danych.
ZNANE_SKOKI = {
    ("CHF", "2015-01-15"),  # SNB porzuca minimalny kurs EUR/CHF
    ("CHF", "2015-01-16"),  # to samo w tabeli C (data obowiazywania dzien pozniej)
    ("NOK", "2020-03-19"),  # pandemia i zalamanie cen ropy
    ("NOK", "2020-03-20"),
    ("NOK", "2020-03-23"),
    ("NOK", "2020-03-24"),
}


def aktualizuj(
    katalog: Path,
    dzis: date,
    pobierz: Callable = nbp.pobierz,
    waluty: list[str] | None = None,
) -> dict:
    """Dociaga brakujace dni tabel A i C, zapisuje CSV i zwraca krotki raport."""
    waluty = waluty or list(WALUTY)
    Path(katalog).mkdir(parents=True, exist_ok=True)
    raport, tabele = {}, {}
    for typ in ("a", "c"):
        stare = wczytaj(katalog, typ)
        brakujace = set(waluty) - set(stare["waluta"])
        if stare.empty or brakujace:
            od = POCZATEK  # nowa waluta albo pierwszy przebieg: cala historia
        else:
            od = stare["data"].max().date() + timedelta(days=1)
        nowe = pobierz(typ, od, dzis, waluty) if od <= dzis else stare.iloc[0:0]
        df = scal(stare, nowe)
        df.to_csv(sciezka(katalog, typ), index=False, float_format="%.6g")
        tabele[typ] = df
        raport[typ] = {
            "nowe": len(df) - len(stare),
            "ostatnia_data": df["data"].max().date().isoformat() if not df.empty else None,
        }
    for typ, inny in (("a", "c"), ("c", "a")):
        wyjatki = ZNANE_SKOKI | potwierdzone_skoki(tabele[typ], tabele[inny])
        raport[typ]["problemy"] = sprawdz(tabele[typ], wyjatki)
    return raport


def main() -> None:
    raport = aktualizuj(Path("dane"), date.today())
    for typ, r in raport.items():
        print(f"tabela {typ.upper()}: +{r['nowe']} wierszy, ostatnia data {r['ostatnia_data']}")
        for p in r["problemy"]:
            print(f"  UWAGA: {p}")
    if any(r["problemy"] for r in raport.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
