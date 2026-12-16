import numpy as np
import pandas as pd
import pytest

from kursy import zmiennosc


def _rezimy(n=3000, seed=11):
    """Kurs z przelaczajaca sie zmiennoscia: na zmiane 250 spokojnych i 250 nerwowych sesji."""
    rng = np.random.default_rng(seed)
    sigma = np.where((np.arange(n) // 250) % 2 == 0, 0.002, 0.008)
    return np.log(4.0) + np.cumsum(rng.normal(0, sigma))


def test_ewma_reaguje_na_wstrzas_i_uzywa_tylko_przeszlosci():
    x = np.log(4.0) + np.cumsum(np.r_[np.full(300, 0.001) * np.tile([1, -1], 150), [0.03], np.zeros(10)])
    s = zmiennosc.ewma(x)
    assert len(s) == len(x)
    assert s[299] == pytest.approx(0.001, rel=0.05)          # stale +-0,1% dziennie
    assert s[300] > 3 * s[299]                                # wstrzas 3% podnosi zmiennosc od razu
    assert s[310] < s[300]                                    # potem wygasa
    s_krotsza = zmiennosc.ewma(x[:301])
    assert s_krotsza[-1] == pytest.approx(s[300])             # wartosc w t nie zalezy od przyszlosci


def test_przedzial_skalowany_szerszy_po_nerwowym_okresie():
    x = _rezimy()
    t_nerwowy, t_spokojny = 1999, 1749                       # bloki nieparzyste (1750-1999) sa nerwowe
    for t, szerszy in ((t_nerwowy, True), (t_spokojny, False)):
        h = x[: t + 1]
        d_s, g_s = zmiennosc.przedzial_skalowany(h, 0.0, 21, 0.8)
        o = h[21:] - h[:-21]
        d_c, g_c = np.quantile(o - o.mean(), [0.1, 0.9])
        assert ((g_s - d_s) > (g_c - d_c)) == szerszy


def test_kalibracja_wg_rezimu():
    x = _rezimy()
    daty = pd.bdate_range("2010-01-01", periods=len(x))
    k = zmiennosc.kalibracja(x, daty, start=1000, krok=5, horyzonty=(21,))
    nerwowy = next(r for r in k if r["h"] == 21 and r["rezim"] == "nerwowy")
    spokojny = next(r for r in k if r["h"] == 21 and r["rezim"] == "spokojny")
    assert nerwowy["pokrycie_stale"] < 0.75 < nerwowy["pokrycie_skalowane"]    # staly przedzial za waski w nerwowych
    assert spokojny["pokrycie_stale"] > 0.9                                     # i za szeroki w spokojnych
    assert abs(spokojny["pokrycie_skalowane"] - 0.8) < abs(spokojny["pokrycie_stale"] - 0.8)
    assert {r["rezim"] for r in k} == {"spokojny", "przecietny", "nerwowy", "razem"}


def test_mieszana_miedzy_biezaca_a_srednia():
    s = np.array([0.01, 0.01, 0.01, 0.03])
    m = zmiennosc.mieszana(s, 0.5)
    assert m[0] == pytest.approx(0.01)
    assert 0.01 < m[-1] < 0.03 and m[-1] == pytest.approx(np.sqrt(0.5 * 0.03 ** 2 + 0.5 * (3 * 0.01 ** 2 + 0.03 ** 2) / 4))


def test_kalibracja_ma_trzy_metody():
    x = _rezimy()
    k = zmiennosc.kalibracja(x, pd.bdate_range("2010-01-01", periods=len(x)), start=1000, krok=10, horyzonty=(5,))
    assert {"pokrycie_stale", "pokrycie_skalowane", "pokrycie_mieszane", "szerokosc_mieszana"} <= set(k[0])
