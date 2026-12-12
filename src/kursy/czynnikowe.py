"""Modele czynnikowe: przewiduja zmiane kursu za h sesji na podstawie cech z kursy.cechy.

Dwa modele:
- ridge: regresja liniowa z kara (wspolczynniki da sie wyjasnic: "roznica stop dziala w strone ...");
- gbm: gradient boosting na drzewach (lapie zaleznosci nieliniowe, ale latwiej sie przeucza).

Uczenie kroczace: model w dniu T uczy sie tylko na dniach s, dla ktorych wynik s+h byl juz znany (s + h <= T).
Ponowne uczenie co `krok_uczenia` sesji, a pomiedzy nimi model przewiduje kazdy dzien.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from kursy import modele
from kursy.cechy import cel

ROZGRZEWKA = 252  # pierwszy rok: cechy roczne jeszcze nie istnieja


def nowy_model(nazwa: str):
    if nazwa == "ridge":
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                             RidgeCV(alphas=np.logspace(-1, 4, 11)))
    if nazwa == "gbm":
        return make_pipeline(SimpleImputer(strategy="median"), HistGradientBoostingRegressor(
            max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=40, l2_regularization=1.0,
            random_state=0))
    raise ValueError(nazwa)


KROK_UCZENIA = {"ridge": 21, "gbm": 63}
NAZWY = {"ridge": "Czynniki: regresja liniowa", "gbm": "Czynniki: gradient boosting"}


def naucz(c: pd.DataFrame, y: pd.Series, T: int, h: int, nazwa: str):
    """Model nauczony na wierszach od ROZGRZEWKA do T - h (cel znany w dniu T)."""
    koniec = T - h + 1
    X, cel_ = c.iloc[ROZGRZEWKA:koniec], y.iloc[ROZGRZEWKA:koniec]
    ok = cel_.notna()
    return nowy_model(nazwa).fit(X[ok], cel_[ok])


def prognozy_kroczace(c: pd.DataFrame, kurs: pd.Series, h: int, start: int, koniec: int, nazwa: str) -> pd.Series:
    """Prognoza zmiany log-kursu za h sesji dla kazdego dnia od start do koniec (wlacznie)."""
    y = cel(kurs, h)
    krok = KROK_UCZENIA[nazwa]
    wynik = pd.Series(np.nan, index=c.index[start:koniec + 1])
    for T in range(start, koniec + 1, krok):
        model = naucz(c, y, T, h, nazwa)
        do = min(T + krok, koniec + 1)
        wynik.iloc[T - start:do - start] = model.predict(c.iloc[T:do])
    return wynik


def backtest(kurs: pd.Series, c: pd.DataFrame, horyzonty: list[int], start: int, krok: int,
             koniec: int | None = None, nazwy: tuple[str, ...] = ("ridge", "gbm")) -> tuple[pd.DataFrame, dict]:
    """Wiersze w tym samym formacie co modele.backtest (te same punkty startu) i dzienne prognozy."""
    x = np.log(kurs.to_numpy())
    koniec = len(x) - 1 - max(horyzonty) if koniec is None else koniec
    punkty = list(range(start, koniec + 1, krok))
    wiersze, dzienne = [], {}
    for nazwa in nazwy:
        for h in horyzonty:
            # dzienne prognozy az do ostatniego dnia z wynikiem (potrzebne do oceny reguly kup/czekaj)
            p = prognozy_kroczace(c, kurs, h, start, len(x) - 1 - h, nazwa)
            dzienne[(nazwa, h)] = p
            for t in punkty:
                s = x[t] + p.iloc[t - start]
                (d80, g80), (d95, g95) = (modele.przedzial(x[: t + 1], 0.0, h, q) for q in (0.8, 0.95))
                wiersze.append((nazwa, h, kurs.index[t], np.exp(s), np.exp(x[t + h]), np.exp(s + d80),
                                np.exp(s + g80), np.exp(s + d95), np.exp(s + g95), np.exp(x[t])))
    kolumny = ["model", "h", "data_prognozy", "prognoza", "rzeczywisty", "dolny80", "gorny80",
               "dolny95", "gorny95", "kurs_startowy"]
    return pd.DataFrame(wiersze, columns=kolumny), dzienne


def wklady(model, wiersz: pd.DataFrame) -> pd.Series:
    """Wklad kazdej cechy w prognoze regresji liniowej (w jednostkach log-zmiany), wzgledem przecietnego dnia."""
    imputer, skaler, ridge = model.named_steps.values()
    z = skaler.transform(imputer.transform(wiersz))[0]
    return pd.Series(ridge.coef_ * z, index=wiersz.columns)
