"""Szansa, ze kurs dotknie progu w ciagu h sesji: sprawdzenie metody z aplikacji (web/src/progi.ts) na historii.

Metoda: kazda droga kursu z historii (h kolejnych zmian), przeskalowana ze zmiennosci z jej dnia do dzisiejszej
(zmiennosc mieszana z zmiennosc.py), bez sredniego trendu, przylozona do dzisiejszego kursu. Szansa to odsetek drog,
ktore dotknely progu. Kalibracja: co `krok` sesji od `start` licze szanse tylko z danych do tego dnia dla progow
0,5-3% ponizej i powyzej kursu, a potem sprawdzam, czy kurs faktycznie dotknal progu.

    uv run python -m kursy.szansa_progu
"""

from pathlib import Path

import numpy as np
import pandas as pd

from kursy import dane
from kursy.zmiennosc import _rezim, ewma, mieszana

ODLEGLOSCI = (0.005, 0.01, 0.02, 0.03)


def _drogi(x: np.ndarray, h: int) -> np.ndarray:
    """Skumulowane, przeskalowane do dzisiejszej zmiennosci drogi kursu przez h sesji (wiersz = dzien startu)."""
    m = mieszana(ewma(x))
    r = np.diff(x) / m[:-1] * m[-1]
    r = r - r.mean()
    c = np.concatenate([[0.0], np.cumsum(r)])
    okna = np.lib.stride_tricks.sliding_window_view(c, h + 1)
    return okna[:, 1:] - okna[:, :1]


def szansa(kurs: np.ndarray, prog: float, h: int, dol: bool) -> float:
    x = np.log(np.asarray(kurs, dtype=float))
    bariera = np.log(prog) - x[-1]
    d = _drogi(x, h)
    return float(np.mean(d.min(1) <= bariera)) if dol else float(np.mean(d.max(1) >= bariera))


def kalibracja(kurs: pd.Series, start: int = 1500, krok: int = 5, horyzonty: tuple[int, ...] = (5, 21, 63)) -> pd.DataFrame:
    x = np.log(kurs.to_numpy())
    s = ewma(x)
    wiersze = []
    for t in range(start, len(x) - max(horyzonty), krok):
        rezim = _rezim(float(np.mean(s[: t + 1] <= s[t]) * 100))
        for h in horyzonty:
            d = _drogi(x[: t + 1], h)
            dol, gora = d.min(1), d.max(1)
            przyszla = x[t + 1: t + h + 1] - x[t]
            for odl in ODLEGLOSCI:
                b_d, b_g = np.log(1 - odl), np.log(1 + odl)
                wiersze.append((h, rezim, float(np.mean(dol <= b_d)), przyszla.min() <= b_d))
                wiersze.append((h, rezim, float(np.mean(gora >= b_g)), przyszla.max() >= b_g))
    df = pd.DataFrame(wiersze, columns=["h", "rezim", "p", "traf"])
    wynik = []
    for h, g in df.groupby("h"):
        for grupa, gg in [*g.groupby("rezim"), ("razem", g)]:
            wynik.append({"h": h, "grupa": grupa, "n": len(gg), "przewidywana": round(gg["p"].mean(), 3),
                          "faktyczna": round(float(gg["traf"].mean()), 3),
                          "brier": round(float(((gg["p"] - gg["traf"]) ** 2).mean()), 4)})
    return pd.DataFrame(wynik)


def main() -> None:
    a = dane.wczytaj(Path("dane"), "a")
    for kod in ("EUR", "USD"):
        g = a[a["waluta"] == kod].set_index("data")["kurs"].sort_index()
        print(kod, f"(od {g.index[1500].date()})")
        print(kalibracja(g).to_string(index=False))


if __name__ == "__main__":
    main()
