"""Modele prognoz kursu, przedzialy niepewnosci i backtest.

Wszystko liczymy na logarytmie kursu: zmiany sa wtedy procentowe i symetryczne,
a prognoza po powrocie exp() zawsze jest dodatnia.
Kazdy model to funkcja (historia_log, h_max) -> sciezka prognoz na h = 1..h_max dni roboczych.
"""

import warnings
from typing import Callable

import numpy as np
import pandas as pd

Model = Callable[[np.ndarray, int], np.ndarray]

ROK = 252  # dni roboczych w roku


def naiwny(x: np.ndarray, h: int) -> np.ndarray:
    """Bladzenie losowe: najlepsza prognoza jutrzejszego kursu to dzisiejszy kurs."""
    return np.full(h, x[-1])


def dryf(x: np.ndarray, h: int, okno: int = ROK) -> np.ndarray:
    """Bladzenie losowe z dryfem: przedluza sredni dzienny ruch z ostatniego roku."""
    okno = min(okno, len(x) - 1)
    nachylenie = (x[-1] - x[-1 - okno]) / okno
    return x[-1] + nachylenie * np.arange(1, h + 1)


def srednia_kroczaca(x: np.ndarray, h: int, okno: int = 21) -> np.ndarray:
    """Srednia z ostatniego miesiaca: wygladza szum dnia."""
    return np.full(h, x[-okno:].mean())


def powrot_do_sredniej(x: np.ndarray, h: int, okno: int = 3 * ROK) -> np.ndarray:
    """AR(1) na poziomie kursu: odchylenie od sredniej z 3 lat wygasa jak phi^h."""
    y = x[-okno:]
    srednia = y.mean()
    a, b = y[:-1] - srednia, y[1:] - srednia
    phi = float(np.clip(np.dot(a, b) / np.dot(a, a), 0.0, 1.0)) if np.dot(a, a) > 0 else 1.0
    return srednia + (x[-1] - srednia) * phi ** np.arange(1, h + 1)


def ets(x: np.ndarray, h: int, okno: int = 2 * ROK) -> np.ndarray:
    """Wygladzanie wykladnicze Holta z tlumionym trendem (statsmodels), na ostatnich 2 latach."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = ExponentialSmoothing(
            x[-okno:], trend="add", damped_trend=True, initialization_method="estimated"
        ).fit()
        sciezka = np.asarray(model.forecast(h))
    return sciezka if np.isfinite(sciezka).all() else naiwny(x, h)


SKLADNIKI_KOMBINACJI: list[Model] = [naiwny, powrot_do_sredniej, ets]


def kombinacja(x: np.ndarray, h: int) -> np.ndarray:
    """Srednia trzech modeli: laczenie prognoz zwykle zmniejsza blad pojedynczego modelu."""
    return np.mean([f(x, h) for f in SKLADNIKI_KOMBINACJI], axis=0)


MODELE: dict[str, Model] = {
    "naiwny": naiwny,
    "dryf": dryf,
    "srednia_kroczaca": srednia_kroczaca,
    "powrot_do_sredniej": powrot_do_sredniej,
    "ets": ets,
    "kombinacja": kombinacja,
}

NAZWY = {
    "naiwny": "Naiwny (kurs jak dziś)",
    "dryf": "Dryf z ostatniego roku",
    "srednia_kroczaca": "Średnia z 21 dni",
    "powrot_do_sredniej": "Powrót do średniej (AR(1))",
    "ets": "Wygładzanie wykładnicze (ETS)",
    "kombinacja": "Kombinacja modeli",
}


def odchylenia(x: np.ndarray, h: int, okno: int | None = None) -> np.ndarray:
    """Zmiany logarytmu kursu w h dni z calej dostepnej historii (albo ostatnich `okno` sesji), wysrodkowane.

    To empiryczny rozklad niepewnosci: o ile kurs zwykle sie odchyla w h dni.
    Nie zakladamy rozkladu normalnego, wiec grube ogony (np. 2015, 2020, 2022) sa uwzglednione.
    Cala historia zamiast 5 lat: w backtescie przedzial 80% na rok trafial w 74% przypadkow zamiast 65%
    (dla krotkich horyzontow bez zmian), bo kilka lat to za malo niezaleznych zmian rocznych.
    """
    y = x if okno is None else x[-okno:]
    zmiany = y[h:] - y[:-h]
    return zmiany - zmiany.mean()


def przedzial(x: np.ndarray, srodek: float, h: int, poziom: float) -> tuple[float, float]:
    o = odchylenia(x, h)
    alfa = (1 - poziom) / 2
    return srodek + np.quantile(o, alfa), srodek + np.quantile(o, 1 - alfa)


def backtest(
    x: np.ndarray,
    daty: pd.DatetimeIndex,
    horyzonty: list[int],
    start: int,
    krok: int = 5,
    koniec: int | None = None,
    wybrane: dict[str, Model] | None = None,
) -> pd.DataFrame:
    """Prognozy z przeszlosci (rolling origin): w punkcie t model widzi tylko dane do t.

    Punkty startu sa wspolne dla wszystkich modeli i horyzontow (od start do koniec,
    co krok sesji), wiec porownanie jest na dokladnie tych samych okresach.
    """
    wybrane = wybrane or MODELE
    h_max = max(horyzonty)
    koniec = len(x) - 1 - h_max if koniec is None else koniec
    wiersze = []
    for t in range(start, koniec + 1, krok):
        historia = x[: t + 1]
        granice = {h: {p: przedzial(historia, 0.0, h, p) for p in (0.8, 0.95)} for h in horyzonty}
        for nazwa, model in wybrane.items():
            sciezka = model(historia, h_max)
            for h in horyzonty:
                s = sciezka[h - 1]
                (d80, g80), (d95, g95) = granice[h][0.8], granice[h][0.95]
                wiersze.append((nazwa, h, daty[t], np.exp(s), np.exp(x[t + h]),
                                np.exp(s + d80), np.exp(s + g80), np.exp(s + d95), np.exp(s + g95), np.exp(x[t])))
    return pd.DataFrame(wiersze, columns=["model", "h", "data_prognozy", "prognoza", "rzeczywisty",
                                          "dolny80", "gorny80", "dolny95", "gorny95", "kurs_startowy"])


def podsumuj(wyniki: pd.DataFrame, krok: int = 5) -> pd.DataFrame:
    """MAE (zl), MAPE (%), pokrycie przedzialow, blad wzgledem naiwnego (<1 = lepszy) i trafnosc kierunku.

    Trafnosc kierunku: jak czesto model dobrze wskazal, czy kurs wzrosnie czy spadnie (tylko modele,
    ktore przewiduja jakas zmiane). p_kierunku: czy trafnosc jest istotnie wyzsza niz 50% (rzut moneta);
    prognozy sie nakladaja, wiec liczbe niezaleznych prob zmniejszamy do n * krok / h.
    """
    from math import erf, sqrt

    w = wyniki.assign(
        blad=(wyniki["prognoza"] - wyniki["rzeczywisty"]).abs(),
        w80=wyniki["rzeczywisty"].between(wyniki["dolny80"], wyniki["gorny80"]),
        w95=wyniki["rzeczywisty"].between(wyniki["dolny95"], wyniki["gorny95"]),
    )
    w["bladp"] = w["blad"] / w["rzeczywisty"] * 100
    s = w.groupby(["model", "h"]).agg(
        mae=("blad", "mean"), mape=("bladp", "mean"), pokrycie80=("w80", "mean"),
        pokrycie95=("w95", "mean"), n=("blad", "size"),
    ).reset_index()
    naiwny_mae = s[s["model"] == "naiwny"].set_index("h")["mae"]
    s["wzgledem_naiwnego"] = s["mae"] / s["h"].map(naiwny_mae)
    trafnosc, p_kierunku = [], []
    for model, h in zip(s["model"], s["h"]):
        g = w[(w["model"] == model) & (w["h"] == h)]
        if "kurs_startowy" not in g or (np.abs(g["prognoza"] / g["kurs_startowy"] - 1) < 1e-9).all():
            trafnosc.append(np.nan)
            p_kierunku.append(np.nan)
            continue
        traf = float((np.sign(g["prognoza"] - g["kurs_startowy"])
                      == np.sign(g["rzeczywisty"] - g["kurs_startowy"])).mean())
        n_ef = len(g) * min(1.0, krok / h)
        z = (traf - 0.5) / sqrt(0.25 / n_ef)
        trafnosc.append(traf)
        p_kierunku.append(1 - 0.5 * (1 + erf(z / sqrt(2))))
    s["trafnosc"] = trafnosc
    s["p_kierunku"] = p_kierunku
    return s


def diebold_mariano(e_model: np.ndarray, e_naiwny: np.ndarray, h: int, krok: int) -> float:
    """Jednostronny test Diebolda-Mariano: p-wartosc hipotezy "model nie jest lepszy od naiwnego".

    Porownuje bledy bezwzgledne. Prognozy na h dni ze startow co `krok` sesji nakladaja sie,
    wiec wariancje liczymy z poprawka Neweya-Westa na (ceil(h/krok) - 1) opoznien.
    """
    from math import ceil, erf, sqrt

    d = np.abs(e_model) - np.abs(e_naiwny)
    n = len(d)
    dc = d - d.mean()
    wariancja = np.dot(dc, dc) / n
    for k in range(1, ceil(h / krok)):
        wariancja += 2 * (1 - k / ceil(h / krok)) * np.dot(dc[k:], dc[:-k]) / n
    if wariancja <= 0:
        return 1.0
    z = d.mean() / sqrt(wariancja / n)
    return float(0.5 * (1 + erf(z / sqrt(2))))  # P(Z <= z): male, gdy model ma wyraznie mniejsze bledy


def istotnosc(wyniki: pd.DataFrame, krok: int) -> pd.DataFrame:
    """p-wartosc testu DM dla kazdego modelu i horyzontu."""
    wiersze = []
    for (model, h), g in wyniki.groupby(["model", "h"]):
        n = wyniki[(wyniki["model"] == "naiwny") & (wyniki["h"] == h)].sort_values("data_prognozy")
        g = g.sort_values("data_prognozy")
        p = 1.0 if model == "naiwny" else diebold_mariano(
            (g["prognoza"] - g["rzeczywisty"]).to_numpy(), (n["prognoza"] - n["rzeczywisty"]).to_numpy(), h, krok)
        wiersze.append((model, h, p))
    return pd.DataFrame(wiersze, columns=["model", "h", "p_dm"])


def wybierz(podsumowanie: pd.DataFrame, h: int, alfa: float = 0.05) -> str:
    """Model do prognozy na zywo: najlepszy z istotnie lepszych od naiwnego, inaczej naiwny."""
    s = podsumowanie[(podsumowanie["h"] == h) & (podsumowanie["p_dm"] < alfa)
                     & (podsumowanie["wzgledem_naiwnego"] < 1)]
    return "naiwny" if s.empty else str(s.sort_values("wzgledem_naiwnego")["model"].iloc[0])
