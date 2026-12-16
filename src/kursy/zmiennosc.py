"""Zmiennosc kursu: jak nerwowy jest teraz rynek i czy przedzialy prognoz sa dobre w kazdych warunkach.

Przedzialy w aplikacji biora rozrzut zmian kursu z calej historii, niezaleznie od tego, czy teraz jest spokojnie,
czy nerwowo. Tutaj porownuje je z przedzialami skalowanymi biezaca zmiennoscia (filtrowana symulacja historyczna,
FHS): zmiany z historii dziele przez zmiennosc z dnia, w ktorym sie zaczely, i mnoze przez dzisiejsza zmiennosc.
Zmiennosc liczona metoda EWMA (RiskMetrics, lambda = 0,94): wazona srednia kwadratow dziennych zmian,
w ktorej nowsze dni licza sie bardziej. W dniu t uzywa tylko danych do t.

Trzecia metoda, mieszana: skala = pierwiastek z (polowa kwadratu biezacej zmiennosci + polowa sredniej
z calej historii do t). Zmiennosc wraca do sredniej, wiec na kilka tygodni naprzod sama biezaca przesadza
(w nerwowych okresach przedzial za szeroki, w spokojnych za waski). Waga 0,5 wybrana po obejrzeniu wynikow
na tym samym backteście, wiec to wynik dopasowany, a nie niezalezny test.
"""

import numpy as np
import pandas as pd

LAMBDA = 0.94
ROK = 252
REZIMY = (("spokojny", 0, 100 / 3), ("przecietny", 100 / 3, 200 / 3), ("nerwowy", 200 / 3, 100.01))


def ewma(x: np.ndarray, lam: float = LAMBDA, start: int = 21) -> np.ndarray:
    """Dzienna zmiennosc (odchylenie standardowe zmian logarytmu) w kazdym dniu, tylko z danych do tego dnia."""
    r = np.diff(x)
    v = float(np.var(r[:start])) if len(r) else 0.0
    wynik = np.empty(len(x))
    wynik[0] = v
    for i in range(1, len(x)):
        v = lam * v + (1 - lam) * r[i - 1] ** 2
        wynik[i] = v
    return np.sqrt(wynik)


WAGA_BIEZACEJ = 0.5


def mieszana(s: np.ndarray, w: float = WAGA_BIEZACEJ) -> np.ndarray:
    """Polaczenie biezacej zmiennosci ze srednia z historii do kazdego dnia (bez zagladania w przyszlosc)."""
    dlugo = np.cumsum(s ** 2) / np.arange(1, len(s) + 1)
    return np.sqrt(w * s ** 2 + (1 - w) * dlugo)


def _z(x: np.ndarray, s: np.ndarray, h: int) -> np.ndarray:
    """Zmiany w h dni wystandaryzowane zmiennoscia z dnia startu (dla kazdego mozliwego startu)."""
    return (x[h:] - x[:-h]) / (s[:-h] * np.sqrt(h))


def przedzial_skalowany(x: np.ndarray, srodek: float, h: int, poziom: float) -> tuple[float, float]:
    s = ewma(x)
    z = _z(x, s, h)
    z = z - z.mean()
    alfa = (1 - poziom) / 2
    skala = s[-1] * np.sqrt(h)
    return srodek + np.quantile(z, alfa) * skala, srodek + np.quantile(z, 1 - alfa) * skala


def przedzial_mieszany(x: np.ndarray, srodek: float, h: int, poziom: float) -> tuple[float, float]:
    """Przedzial w logarytmach ze skala mieszana (ta sama miara do standaryzacji historii i do dzisiejszej skali)."""
    m = mieszana(ewma(x))
    z = _z(x, m, h)
    z = z - z.mean()
    alfa = (1 - poziom) / 2
    skala = m[-1] * np.sqrt(h)
    return srodek + np.quantile(z, alfa) * skala, srodek + np.quantile(z, 1 - alfa) * skala


def _rezim(percentyl: float) -> str:
    return next(n for n, od, do in REZIMY if od <= percentyl < do)


def kalibracja(x: np.ndarray, daty: pd.DatetimeIndex, start: int, krok: int = 5,
               horyzonty: tuple[int, ...] = (5, 21), poziom: float = 0.8) -> list[dict]:
    """Pokrycie przedzialu (staly vs skalowany) dla prognozy naiwnej, osobno w spokojnych, przecietnych i nerwowych okresach.

    Rezim w dniu t: percentyl dzisiejszej zmiennosci EWMA na tle calej historii do t (tercyle)."""
    s = ewma(x)
    m = mieszana(s)
    alfa = (1 - poziom) / 2
    zz = {h: _z(x, s, h) for h in horyzonty}
    zm = {h: _z(x, m, h) for h in horyzonty}
    wiersze = []

    def granice(z: np.ndarray, skala: float) -> tuple[float, float]:
        z = z - z.mean()
        return np.quantile(z, alfa) * skala, np.quantile(z, 1 - alfa) * skala

    for t in range(start, len(x) - 1 - max(horyzonty), krok):
        rezim = _rezim(float(np.mean(s[: t + 1] <= s[t]) * 100))
        for h in horyzonty:
            o = x[h: t + 1] - x[: t + 1 - h]
            d_c, g_c = np.quantile(o - o.mean(), [alfa, 1 - alfa])
            d_s, g_s = granice(zz[h][: t - h + 1], s[t] * np.sqrt(h))
            d_m, g_m = granice(zm[h][: t - h + 1], m[t] * np.sqrt(h))
            fakt = x[t + h] - x[t]
            wiersze.append((h, rezim, d_c <= fakt <= g_c, d_s <= fakt <= g_s, d_m <= fakt <= g_m,
                            (g_c - d_c) * 100, (g_s - d_s) * 100, (g_m - d_m) * 100))
    df = pd.DataFrame(wiersze, columns=["h", "rezim", "w_stalym", "w_skalowanym", "w_mieszanym",
                                        "szer_stala", "szer_skalowana", "szer_mieszana"])
    wynik = []
    for h in horyzonty:
        dh = df[df["h"] == h]
        for rezim, g in [(n, dh[dh["rezim"] == n]) for n, _, _ in REZIMY] + [("razem", dh)]:
            if g.empty:
                continue
            wynik.append({"h": h, "rezim": rezim, "n": len(g),
                          "pokrycie_stale": round(float(g["w_stalym"].mean()), 3),
                          "pokrycie_skalowane": round(float(g["w_skalowanym"].mean()), 3),
                          "pokrycie_mieszane": round(float(g["w_mieszanym"].mean()), 3),
                          "szerokosc_stala": round(float(g["szer_stala"].mean()), 2),
                          "szerokosc_skalowana": round(float(g["szer_skalowana"].mean()), 2),
                          "szerokosc_mieszana": round(float(g["szer_mieszana"].mean()), 2)})
    return wynik


def analiza(kurs: pd.Series, start_backtestu: str, krok: int = 5, lat: int = 5) -> dict:
    x = np.log(kurs.to_numpy())
    daty = kurs.index
    s = ewma(x)
    roczna = s * np.sqrt(ROK) * 100
    od = max(0, len(x) - lat * ROK)
    punkty = list(range(len(x) - 1, od - 1, -krok))[::-1]
    start = int(daty.searchsorted(pd.Timestamp(start_backtestu)))
    return {
        "teraz": round(float(roczna[-1]), 2),
        "percentyl": round(float(np.mean(s <= s[-1]) * 100), 1),
        "rezim": _rezim(float(np.mean(s <= s[-1]) * 100)),
        "mediana": round(float(np.median(roczna[ROK:])), 2),
        "seria": {"daty": [daty[i].date().isoformat() for i in punkty], "wartosci": [round(float(roczna[i]), 2) for i in punkty]},
        "kalibracja": kalibracja(x, daty, start, krok),
    }
