import numpy as np
import pandas as pd

from kursy import modele


def test_naiwny_powtarza_ostatnia_wartosc():
    assert list(modele.naiwny(np.array([1.0, 2.0, 3.0]), 3)) == [3.0, 3.0, 3.0]


def test_dryf_przedluza_staly_trend():
    x = np.arange(300) * 0.01
    p = modele.dryf(x, 2)
    assert np.allclose(p, [3.0, 3.01])


def test_srednia_kroczaca_jest_plaska():
    x = np.r_[np.zeros(100), np.ones(21)]
    assert np.allclose(modele.srednia_kroczaca(x, 4), 1.0)


def test_powrot_do_sredniej_zbiega_do_sredniej():
    rng = np.random.default_rng(1)
    x = np.zeros(2000)
    for t in range(1, 2000):
        x[t] = 0.98 * x[t - 1] + rng.normal(0, 0.01)
    x[-1] = 0.2  # daleko od sredniej 0
    p = modele.powrot_do_sredniej(x, 252)
    assert p[0] < 0.2
    assert abs(p[-1]) < 0.05
    assert np.all(np.diff(p) <= 0)


def test_ets_daje_skonczona_sciezke():
    rng = np.random.default_rng(2)
    x = np.cumsum(rng.normal(0, 0.005, 600)) + 1.4
    p = modele.ets(x, 30)
    assert p.shape == (30,) and np.isfinite(p).all()


def test_kombinacja_to_srednia_skladnikow():
    x = np.r_[np.zeros(1000), 0.1]
    p = modele.kombinacja(x, 5)
    skladniki = np.mean([f(x, 5) for f in modele.SKLADNIKI_KOMBINACJI], axis=0)
    assert np.allclose(p, skladniki)


def test_odchylenia_sa_wysrodkowane_i_rosna_z_horyzontem():
    rng = np.random.default_rng(3)
    x = np.cumsum(rng.normal(0.001, 0.005, 2000))
    o1 = modele.odchylenia(x, 1)
    o21 = modele.odchylenia(x, 21)
    assert abs(o1.mean()) < 1e-12
    assert o21.std() > 3 * o1.std()


def test_przedzial_otacza_srodek():
    rng = np.random.default_rng(4)
    x = np.cumsum(rng.normal(0, 0.005, 2000))
    d, g = modele.przedzial(x, srodek=1.0, h=10, poziom=0.8)
    assert d < 1.0 < g


def _daty(n):
    return pd.bdate_range("2015-01-01", periods=n)


def test_backtest_wszystkie_modele_na_tych_samych_punktach():
    rng = np.random.default_rng(5)
    x = np.cumsum(rng.normal(0, 0.004, 1500)) + 1.4
    wyniki = modele.backtest(x, _daty(1500), horyzonty=[1, 21], start=1000, krok=20,
                             wybrane={"naiwny": modele.naiwny, "dryf": modele.dryf})
    punkty = wyniki.groupby(["model", "h"])["data_prognozy"].apply(tuple)
    assert punkty.nunique() == 1  # te same daty startu dla kazdego modelu i horyzontu
    assert {"prognoza", "rzeczywisty", "dolny80", "gorny80", "dolny95", "gorny95"} <= set(wyniki.columns)


def test_podsumowanie_liczy_bledy_i_relacje_do_naiwnego():
    wyniki = pd.DataFrame({
        "model": ["naiwny", "naiwny", "inny", "inny"],
        "h": [1, 1, 1, 1],
        "prognoza": [4.0, 4.0, 4.1, 4.0],
        "rzeczywisty": [4.2, 3.8, 4.2, 3.8],
        "dolny80": [3.9] * 4, "gorny80": [4.1] * 4,
        "dolny95": [3.7] * 4, "gorny95": [4.3] * 4,
    })
    s = modele.podsumuj(wyniki).set_index("model")
    assert np.isclose(s.loc["naiwny", "mae"], 0.2)
    assert np.isclose(s.loc["inny", "mae"], 0.15)
    assert np.isclose(s.loc["inny", "wzgledem_naiwnego"], 0.75)
    assert np.isclose(s.loc["naiwny", "pokrycie80"], 0.0)
    assert np.isclose(s.loc["naiwny", "pokrycie95"], 1.0)
    assert np.isclose(s.loc["naiwny", "mape"], np.mean([0.2 / 4.2, 0.2 / 3.8]) * 100)


def test_diebold_mariano_wykrywa_wyraznie_lepszy_model_i_nie_wykrywa_takiego_samego():
    rng = np.random.default_rng(6)
    e_naiwny = rng.normal(0, 1, 400)
    lepszy = modele.diebold_mariano(e_naiwny * 0.5, e_naiwny, h=1, krok=1)
    taki_sam = modele.diebold_mariano(rng.normal(0, 1, 400), e_naiwny, h=1, krok=1)
    assert lepszy < 0.01
    assert taki_sam > 0.05


def test_wybor_modelu_bierze_naiwny_gdy_nikt_go_istotnie_nie_bije():
    s = pd.DataFrame({"model": ["naiwny", "ets", "dryf"], "h": [5, 5, 5],
                      "wzgledem_naiwnego": [1.0, 0.99, 0.95], "p_dm": [1.0, 0.4, 0.01]})
    assert modele.wybierz(s, 5) == "dryf"
    s.loc[2, "p_dm"] = 0.3
    assert modele.wybierz(s, 5) == "naiwny"


def test_odchylenia_domyslnie_z_calej_historii_a_okno_je_skraca():
    x = np.r_[np.cumsum(np.full(2000, 0.01)), np.zeros(10)]
    assert len(modele.odchylenia(x, 1)) == len(x) - 1
    assert len(modele.odchylenia(x, 1, okno=100)) == 99


def test_podsumowanie_liczy_trafnosc_kierunku_dla_modeli_z_kierunkiem():
    wyniki = pd.DataFrame({
        "model": ["naiwny"] * 4 + ["ridge"] * 4,
        "h": [21] * 8,
        "data_prognozy": list(pd.bdate_range("2024-01-01", periods=4)) * 2,
        "kurs_startowy": [4.0] * 8,
        "prognoza": [4.0] * 4 + [4.1, 3.9, 4.1, 3.9],
        "rzeczywisty": [4.2, 3.8, 4.2, 4.2] * 2,
        "dolny80": [3.0] * 8, "gorny80": [5.0] * 8, "dolny95": [3.0] * 8, "gorny95": [5.0] * 8,
    })
    s = modele.podsumuj(wyniki, krok=5).set_index("model")
    assert np.isnan(s.loc["naiwny", "trafnosc"])
    assert np.isclose(s.loc["ridge", "trafnosc"], 0.75)
    assert 0 < s.loc["ridge", "p_kierunku"] < 1
