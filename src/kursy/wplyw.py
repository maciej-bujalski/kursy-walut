"""Co rusza kursem: wplyw czynnikow rynkowych na tygodniowe zmiany kursu zlotego.

Uzywam zmian tygodniowych (5 sesji), a nie dziennych: fixing NBP jest okolo 11:45, a rynki w USA
zamykaja sie wieczorem, wiec dzienne zmiany sa przesuniete w czasie i zanizaja zwiazek. Na tygodniu
to przesuniecie jest malo istotne. Zmiany licze kazdego dnia (okna sie nakladaja), bo przy tygodniach
liczonych tylko co 5 sesji wynik zalezal od dnia tygodnia, od ktorego zaczyna sie siatka. Nakladanie
okien poprawiaja bledy standardowe Neweya-Westa.

To opis wspolnego ruchu (regresja), nie dowod przyczyny ani prognoza: mowi, jak kurs zwykle reagowal,
gdy czynnik sie zmienial w tym samym tygodniu.
"""

import numpy as np
import pandas as pd
import statsmodels.api as sm

from kursy.czynniki import na_dzien

# nazwa -> (seria, przeksztalcenie, jednostka, opis)
CZYNNIKI: dict[str, tuple[str, str, str, str]] = {
    "eurusd": ("DEXUSEU", "log", "%", "Euro wobec dolara"),
    "vix": ("VIXCLS", "roznica", "pkt", "Strach na rynkach (VIX)"),
    "sp500": ("SP500", "log", "%", "Akcje w USA (S&P 500)"),
    "ropa": ("DCOILBRENTEU", "log", "%", "Ropa Brent"),
    "obligacje": ("DGS10", "roznica", "pkt proc.", "Rentowność obligacji USA"),
}
KROK = 5


def zmiany(kurs: pd.Series, czynniki: dict[str, pd.Series], krok: int = KROK) -> pd.DataFrame:
    """Zmiany za `krok` sesji liczone kazdego dnia. Kurs w % (log), czynniki w swoich jednostkach."""
    daty = kurs.index
    df = pd.DataFrame({"waluta": 100 * np.log(kurs).diff(krok)})
    for nazwa, (seria, przeksztalcenie, _, _) in CZYNNIKI.items():
        if seria not in czynniki:
            continue
        v = na_dzien(czynniki[seria], daty, opoznienie_dni=1)
        df[nazwa] = 100 * np.log(v).diff(krok) if przeksztalcenie == "log" else v.diff(krok)
    return df.dropna()


def _zmienne(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c != "waluta" and df[c].std() > 1e-12]


def regresja(df: pd.DataFrame, okno: int = 756, krok: int = KROK) -> dict:
    """OLS tygodniowej zmiany kursu na zmiany czynnikow z ostatnich `okno` sesji (domyslnie 3 lata).

    Bledy standardowe Neweya-Westa (krok - 1 opoznien), bo sasiednie okna maja wspolne dni."""
    d = df.iloc[-okno:]
    kolumny = _zmienne(d)
    model = sm.OLS(d["waluta"], sm.add_constant(d[kolumny]))
    wynik = model.fit(cov_type="HAC", cov_kwds={"maxlags": krok - 1}) if krok > 1 else model.fit()
    przedzial = wynik.conf_int(alpha=0.10)
    wsp = []
    for c in kolumny:
        sd = float(d[c].std())
        wsp.append({
            "czynnik": c, "opis": CZYNNIKI[c][3], "jednostka": CZYNNIKI[c][2],
            "beta": round(float(wynik.params[c]), 4), "sd": round(sd, 3),
            "efekt_sd": round(float(wynik.params[c]) * sd, 3),
            "efekt_od": round(float(przedzial.loc[c, 0]) * sd, 3), "efekt_do": round(float(przedzial.loc[c, 1]) * sd, 3),
            "p": round(float(wynik.pvalues[c]), 4),
        })
    wsp.sort(key=lambda w: -abs(w["efekt_sd"]))
    return {"r2": round(float(wynik.rsquared), 3), "n": int(wynik.nobs), "reszta_sd": round(float(np.sqrt(wynik.scale)), 3),
            "stala": round(float(wynik.params["const"]), 4),
            "od": d.index[0].date().isoformat(), "do": d.index[-1].date().isoformat(), "wspolczynniki": wsp}


def rozklad(df: pd.DataFrame, reg: dict, tygodnie: int = 4, krok: int = KROK) -> dict:
    """Zmiana kursu z ostatnich tygodni rozlozona na wklad czynnikow (beta * ruch czynnika) i reszte.

    Bierze `tygodnie` rozlacznych okien od konca (co `krok` wierszy), wiec ich suma to zmiana za caly okres."""
    d = df.iloc[::-1].iloc[::krok].iloc[:tygodnie].iloc[::-1]
    zmiana = float(d["waluta"].sum())
    czynniki = []
    for w in reg["wspolczynniki"]:
        ruch = float(d[w["czynnik"]].sum())
        czynniki.append({"czynnik": w["czynnik"], "opis": w["opis"], "jednostka": w["jednostka"],
                         "ruch": round(ruch, 3), "wklad": round(w["beta"] * ruch, 3)})
    reszta = zmiana - sum(x["wklad"] for x in czynniki)
    i = len(df) - 1 - tygodnie * krok
    start = df.index[i] if i >= 0 else d.index[0]  # poczatek pierwszego tygodnia
    return {"od": start.date().isoformat(), "do": d.index[-1].date().isoformat(), "tygodnie": tygodnie,
            "zmiana": round(zmiana, 3), "reszta": round(reszta, 3), "czynniki": czynniki}


def korelacje(df: pd.DataFrame, okno_kroczace: int = 126, ile: int = 1260, co: int = 5) -> list[dict]:
    """Korelacja zmian kursu z kazdym czynnikiem: z ostatniego roku, z 5 lat i kroczaca (pol roku, punkt co tydzien)."""
    wynik = []
    for c in _zmienne(df):
        kroczaca = df["waluta"].rolling(okno_kroczace).corr(df[c]).dropna().iloc[-ile:].iloc[::-1].iloc[::co].iloc[::-1]
        wynik.append({
            "czynnik": c, "opis": CZYNNIKI[c][3],
            "rok": round(float(df["waluta"].iloc[-252:].corr(df[c].iloc[-252:])), 3),
            "piec_lat": round(float(df["waluta"].iloc[-1260:].corr(df[c].iloc[-1260:])), 3),
            "kroczaca": {"daty": [d.date().isoformat() for d in kroczaca.index],
                         "wartosci": [round(float(v), 3) for v in kroczaca]},
        })
    return wynik


def analiza(kurs: pd.Series, czynniki: dict[str, pd.Series]) -> dict | None:
    df = zmiany(kurs, czynniki)
    if len(df) < 300 or not _zmienne(df):
        return None
    reg = regresja(df)
    return {"regresja": reg, "rozklad": rozklad(df, reg), "korelacje": korelacje(df)}
