"""Czynniki, ktore moga wplywac na kurs zlotego: stopy procentowe, nastroje rynkowe, ropa, dolar.

Zrodla (bez kluczy API):
- FRED (Bank Rezerwy Federalnej w St. Louis): stopy EBC, Fed, Banku Anglii, stopy 3M z OECD, VIX, Brent, EUR/USD, obligacje USA;
- archiwum stop procentowych NBP (stopa referencyjna).

Najwazniejsza zasada: w dniu t model moze znac tylko wartosci opublikowane przed t.
Dane dzienne z USA bierzemy z poprzedniego dnia (fixing NBP jest przed zamknieciem rynkow w USA),
a miesieczne dopiero od pierwszego dnia drugiego miesiaca po okresie, ktorego dotycza.
"""

import io
import time
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import httpx
import pandas as pd

from kursy.konfiguracja import POCZATEK

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv"
NBP_STOPY = "https://static.nbp.pl/dane/stopy/stopy_procentowe_archiwum.xml"

# Seria z FRED -> czy miesieczna
SERIE_FRED: dict[str, bool] = {
    "ECBDFR": False,   # stopa depozytowa EBC
    "DFF": False,      # stopa Fed
    "IUDSOIA": False,  # SONIA, stopa overnight w Wielkiej Brytanii
    "IR3TIB01CHM156N": True,  # stopa 3M Szwajcaria (OECD)
    "IR3TIB01CZM156N": True,  # stopa 3M Czechy
    "IR3TIB01NOM156N": True,  # stopa 3M Norwegia
    "VIXCLS": False,   # indeks zmiennosci S&P 500: "strach" na rynkach
    "DCOILBRENTEU": False,  # ropa Brent (USD)
    "DEXUSEU": False,  # dolary za euro
    "DGS10": False,    # rentownosc 10-letnich obligacji USA
}

# Waluta -> seria stopy procentowej jej banku centralnego (albo rynku miedzybankowego)
STOPA_ZAGRANICZNA = {
    "EUR": "ECBDFR", "USD": "DFF", "GBP": "IUDSOIA",
    "CHF": "IR3TIB01CHM156N", "CZK": "IR3TIB01CZM156N", "NOK": "IR3TIB01NOM156N",
}


def pobierz_fred(seria: str, od: date, klient: httpx.Client, proby: int = 4) -> pd.Series:
    for proba in range(proby):
        try:
            odp = klient.get(FRED, params={"id": seria, "cosd": od.isoformat()}, timeout=60)
            if odp.status_code < 500:
                break
        except httpx.TransportError:
            if proba == proby - 1:
                raise
        time.sleep(5 * (proba + 1))
    odp.raise_for_status()
    df = pd.read_csv(io.StringIO(odp.text), na_values=["."])
    s = pd.Series(df.iloc[:, 1].to_numpy(dtype=float), index=pd.to_datetime(df.iloc[:, 0]), name=seria)
    return s.dropna()


def pobierz_stope_nbp(klient: httpx.Client) -> pd.Series:
    odp = klient.get(NBP_STOPY, timeout=60)
    odp.raise_for_status()
    korzen = ET.fromstring(odp.content)
    wiersze = []
    for pozycje in korzen.iter("pozycje"):
        for p in pozycje.iter("pozycja"):
            if p.get("id") == "ref":
                wiersze.append((pd.Timestamp(pozycje.get("obowiazuje_od")),
                                float(p.get("oprocentowanie").replace(",", "."))))
    return pd.Series(dict(wiersze), name="NBP_REF").sort_index()


def na_dzien(seria: pd.Series, daty: pd.DatetimeIndex, opoznienie_dni: int = 0,
             miesieczna: bool = False) -> pd.Series:
    """Wartosc serii znana w kazdym z dni `daty` (ostatnia opublikowana, bez zagladania w przyszlosc)."""
    s = seria.dropna().sort_index()
    if miesieczna:
        s.index = s.index + pd.DateOffset(months=2)  # srednia z miesiaca m jest pewnie znana od 1. dnia m+2
    else:
        s.index = s.index + pd.Timedelta(days=opoznienie_dni)
    s = s[~s.index.duplicated(keep="last")]
    return s.reindex(s.index.union(daty)).ffill().reindex(daty)


def aktualizuj(katalog: Path, klient: httpx.Client | None = None) -> pd.DataFrame:
    """Pobiera wszystkie czynniki od poczatku historii i zapisuje dane/czynniki.csv (format dlugi)."""
    wlasny = klient is None
    klient = klient or httpx.Client(follow_redirects=True, headers={"User-Agent": "curl/8.7.1"})
    try:
        od = date(POCZATEK.year - 1, 1, 1)
        serie = [pobierz_fred(s, od, klient) for s in SERIE_FRED]
        serie.append(pobierz_stope_nbp(klient))
    finally:
        if wlasny:
            klient.close()
    df = pd.concat([s.rename_axis("data").reset_index(name="wartosc").assign(seria=s.name) for s in serie])
    df = df[["data", "seria", "wartosc"]]
    df.to_csv(Path(katalog) / "czynniki.csv", index=False)
    return df


def wczytaj(katalog: Path) -> dict[str, pd.Series]:
    df = pd.read_csv(Path(katalog) / "czynniki.csv", parse_dates=["data"])
    return {nazwa: g.set_index("data")["wartosc"].sort_index() for nazwa, g in df.groupby("seria")}


def main() -> None:
    df = aktualizuj(Path("dane"))
    for nazwa, g in df.groupby("seria"):
        print(f"{nazwa}: {len(g)} wartosci, ostatnia {g['data'].max().date()}")


if __name__ == "__main__":
    main()
