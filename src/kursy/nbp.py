"""Pobieranie tabel kursow z publicznego API NBP (https://api.nbp.pl).

Tabela A: kursy srednie. Tabela C: kupno i sprzedaz (kursy dla klientow, z marza).
API oddaje maksymalnie 93 dni na jedno zapytanie, wiec dluzsze zakresy dzielimy na kawalki.
"""

import time
from datetime import date, timedelta

import httpx
import pandas as pd

ADRES = "https://api.nbp.pl/api"
MAKS_DNI = 93


def okresy(od: date, do: date, maks_dni: int = MAKS_DNI) -> list[tuple[date, date]]:
    """Dzieli zakres [od, do] na stykajace sie kawalki po najwyzej maks_dni dni."""
    wynik = []
    poczatek = od
    while poczatek <= do:
        koniec = min(poczatek + timedelta(days=maks_dni - 1), do)
        wynik.append((poczatek, koniec))
        poczatek = koniec + timedelta(days=1)
    return wynik


def parsuj_a(tabele: list[dict], waluty: list[str]) -> pd.DataFrame:
    wiersze = [
        (t["effectiveDate"], k["code"], k["mid"])
        for t in tabele
        for k in t["rates"]
        if k["code"] in waluty
    ]
    df = pd.DataFrame(wiersze, columns=["data", "waluta", "kurs"])
    df["data"] = pd.to_datetime(df["data"])
    return df


def parsuj_c(tabele: list[dict], waluty: list[str]) -> pd.DataFrame:
    wiersze = [
        (t["effectiveDate"], k["code"], k["bid"], k["ask"])
        for t in tabele
        for k in t["rates"]
        if k["code"] in waluty
    ]
    df = pd.DataFrame(wiersze, columns=["data", "waluta", "kupno", "sprzedaz"])
    df["data"] = pd.to_datetime(df["data"])
    return df


def _pobierz_okres(klient: httpx.Client, typ: str, od: date, do: date, proby: int, pauza: float) -> list[dict]:
    sciezka = f"/exchangerates/tables/{typ}/{od.isoformat()}/{do.isoformat()}/"
    for proba in range(proby):
        odp = klient.get(sciezka, params={"format": "json"}, headers={"Accept": "application/json"})
        if odp.status_code == 404:  # brak tabel w tym okresie (np. same swieta)
            return []
        if odp.status_code < 500 and odp.status_code != 429:
            odp.raise_for_status()
            return odp.json()
        time.sleep(pauza * (proba + 1))
    odp.raise_for_status()
    return []


def pobierz(
    typ: str,
    od: date,
    do: date,
    waluty: list[str],
    klient: httpx.Client | None = None,
    proby: int = 4,
    pauza: float = 2.0,
) -> pd.DataFrame:
    """Pobiera tabele A albo C za caly zakres dat i zwraca ramke w dlugim formacie."""
    wlasny = klient is None
    klient = klient or httpx.Client(base_url=ADRES, timeout=30)
    try:
        tabele = []
        for a, b in okresy(od, do):
            tabele += _pobierz_okres(klient, typ, a, b, proby, pauza)
    finally:
        if wlasny:
            klient.close()
    parser = parsuj_a if typ == "a" else parsuj_c
    return parser(tabele, waluty)
