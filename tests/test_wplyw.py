import numpy as np
import pandas as pd
import pytest

from kursy import wplyw


def _tygodnie(n=300, seed=1):
    rng = np.random.default_rng(seed)
    daty = pd.date_range(end="2026-12-11", periods=n, freq="W-FRI")
    df = pd.DataFrame({
        "eurusd": rng.normal(0, 1.0, n), "vix": rng.normal(0, 3.0, n), "ropa": rng.normal(0, 4.0, n),
        "obligacje": np.zeros(n),  # stala: bez zmiennosci, regresja ma ja pominac
    }, index=daty)
    df["waluta"] = -0.5 * df["eurusd"] + 0.06 * df["vix"] + rng.normal(0, 0.3, n)
    return df


def test_zmiany_tygodniowe_liczone_kazdego_dnia():
    daty = pd.bdate_range(end="2026-12-11", periods=60)
    kurs = pd.Series(np.linspace(4.0, 4.6, 60), index=daty)
    vix = pd.Series(np.arange(80, dtype=float), index=pd.bdate_range(end="2026-12-11", periods=80))
    df = wplyw.zmiany(kurs, {"VIXCLS": vix})
    assert df.index[-1] == daty[-1]
    assert df.index[-2] == daty[-2]                                # okna nakladaja sie: wiersz na kazda sesje
    assert list(df.columns) == ["waluta", "vix"]
    assert df["vix"].iloc[-1] == pytest.approx(5.0)                # VIX w punktach: +1 dziennie
    assert df["waluta"].iloc[-1] == pytest.approx(100 * np.log(kurs.iloc[-1] / kurs.iloc[-6]))


def test_regresja_odzyskuje_wplyw_i_pomija_stale():
    r = wplyw.regresja(_tygodnie(), okno=260, krok=1)
    wsp = {w["czynnik"]: w for w in r["wspolczynniki"]}
    assert "obligacje" not in wsp
    assert wsp["eurusd"]["beta"] == pytest.approx(-0.5, abs=0.05)
    assert wsp["vix"]["beta"] == pytest.approx(0.06, abs=0.02)
    assert wsp["eurusd"]["p"] < 0.001 and wsp["ropa"]["p"] > 0.01
    assert wsp["eurusd"]["efekt_sd"] == pytest.approx(wsp["eurusd"]["beta"] * wsp["eurusd"]["sd"], abs=1e-3)
    assert r["r2"] > 0.7 and r["n"] == 260 and r["reszta_sd"] == pytest.approx(0.3, abs=0.05)


def test_rozklad_sumuje_sie_do_zmiany_kursu():
    df = _tygodnie()
    r = wplyw.regresja(df, okno=260, krok=1)
    roz = wplyw.rozklad(df, r, tygodnie=4, krok=1)
    suma = sum(x["wklad"] for x in roz["czynniki"]) + roz["reszta"]
    assert suma == pytest.approx(roz["zmiana"], abs=0.01)
    assert roz["zmiana"] == pytest.approx(df["waluta"].iloc[-4:].sum(), abs=0.01)
    assert roz["od"] == df.index[-5].date().isoformat() and roz["do"] == df.index[-1].date().isoformat()


def test_korelacje_rok_piec_lat_i_kroczaca():
    k = wplyw.korelacje(_tygodnie(), okno_kroczace=26, ile=260, co=1)
    eur = next(x for x in k if x["czynnik"] == "eurusd")
    assert -1 <= eur["rok"] <= 1 and eur["rok"] < -0.5 and eur["piec_lat"] < -0.5
    assert len(eur["kroczaca"]["daty"]) == len(eur["kroczaca"]["wartosci"]) <= 260
    assert all(x["czynnik"] != "obligacje" for x in k)


def test_rozklad_na_nakladajacych_sie_oknach_bierze_rozlaczne_tygodnie():
    daty = pd.bdate_range(end="2026-12-11", periods=400)
    rng = np.random.default_rng(3)
    kurs = pd.Series(4 * np.exp(np.cumsum(rng.normal(0, 0.004, 400))), index=daty)
    vix = pd.Series(20 + np.cumsum(rng.normal(0, 0.5, 450)), index=pd.bdate_range(end="2026-12-11", periods=450))
    df = wplyw.zmiany(kurs, {"VIXCLS": vix})
    roz = wplyw.rozklad(df, wplyw.regresja(df, okno=300), tygodnie=4)
    assert roz["zmiana"] == pytest.approx(100 * np.log(kurs.iloc[-1] / kurs.iloc[-21]), abs=0.01)  # 4 tygodnie = 20 sesji
    assert roz["od"] == daty[-21].date().isoformat()
