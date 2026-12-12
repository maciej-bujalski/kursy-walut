"""Eksport tabel do Power BI (CSV: srednik, przecinek dziesietny, UTF-8 z BOM, jak lubi polski Excel/Power BI).

    uv run python -m kursy.eksport   ->   eksport/*.csv
"""

from pathlib import Path

import numpy as np
import pandas as pd

from kursy import analiza, budowa, dane, modele
from kursy.konfiguracja import HORYZONTY, WALUTY


def _zapisz(df: pd.DataFrame, plik: Path) -> None:
    df.to_csv(plik, sep=";", decimal=",", index=False, encoding="utf-8-sig")


def eksportuj(katalog_danych: Path, wyjscie: Path, waluty: dict[str, str] = WALUTY,
              start_backtestu: str = budowa.START_BACKTESTU, krok: int = budowa.KROK) -> None:
    wyjscie = Path(wyjscie)
    wyjscie.mkdir(parents=True, exist_ok=True)
    a = dane.wczytaj(katalog_danych, "a")
    c = dane.wczytaj(katalog_danych, "c")
    a = a[a["waluta"].isin(waluty)]
    kursy = a.merge(c, on=["data", "waluta"], how="left")
    kursy["marza_proc"] = analiza.marza(kursy).round(4)
    _zapisz(kursy, wyjscie / "kursy.csv")
    _zapisz(pd.DataFrame({"waluta": list(waluty), "nazwa": list(waluty.values())}), wyjscie / "waluty.csv")

    sygnaly, prognozy, backtesty, szczegoly = [], [], [], []
    for kod, nazwa in waluty.items():
        w = budowa.waluta(a, c, kod, nazwa, start_backtestu, krok)
        s = w["sygnal"]
        sygnaly.append({"waluta": kod, "data": s["data"], "kurs": s["kurs"], "pozycja": s["pozycja"], "ocena": s["ocena"],
                        **{f"percentyl_{d}": o["percentyl"] for d, o in s["okna"].items()},
                        **{f"odchylenie_{d}_proc": o["odchylenie"] for d, o in s["okna"].items()}})
        prognozy += [{"waluta": kod, **p} for p in w["prognozy"]]
        backtesty += [{"waluta": kod, **r} for r in w["backtest"]]
        # pojedyncze prognozy z backtestu: do wykresu "prognoza vs rzeczywistosc" w Power BI
        s_kurs = a[a["waluta"] == kod].set_index("data")["kurs"].sort_index()
        x = np.log(s_kurs.to_numpy())
        start = int(s_kurs.index.searchsorted(pd.Timestamp(start_backtestu)))
        wyn = modele.backtest(x, s_kurs.index, list(HORYZONTY), start=start, krok=krok)
        szczegoly.append(wyn.assign(waluta=kod))
    _zapisz(pd.DataFrame(sygnaly), wyjscie / "sygnal.csv")
    _zapisz(pd.DataFrame(prognozy), wyjscie / "prognozy.csv")
    _zapisz(pd.DataFrame(backtesty), wyjscie / "backtest.csv")
    szczegoly = pd.concat(szczegoly)
    liczbowe = szczegoly.select_dtypes("number").columns
    szczegoly[liczbowe] = szczegoly[liczbowe].round(6)
    _zapisz(szczegoly, wyjscie / "backtest_prognozy.csv")


def main() -> None:
    eksportuj(Path("dane"), Path("eksport"))
    print("Zapisano eksport/*.csv")


if __name__ == "__main__":
    main()
