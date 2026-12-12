import numpy as np
import pandas as pd

from kursy import sygnal


def _seria(wartosci, koniec="2026-12-11"):
    return pd.Series(wartosci, index=pd.bdate_range(end=koniec, periods=len(wartosci)))


def test_percentyl_to_odsetek_sesji_ponizej_dzisiejszego_kursu():
    s = _seria([1, 2, 3, 4, 2.5])
    assert sygnal.percentyl(s, dni=30) == 50.0


def test_ocena_nisko_gdy_kurs_najnizszy_od_roku():
    s = _seria(np.r_[np.linspace(5, 4.5, 300), 4.2])
    w = sygnal.sygnal(s)
    assert w["okna"]["90"]["percentyl"] == 0.0
    assert w["ocena"] == "nisko"
    assert w["okna"]["90"]["odchylenie"] < 0


def test_ocena_wysoko_i_przecietnie():
    assert sygnal.sygnal(_seria(np.r_[np.linspace(4, 4.5, 300), 4.6]))["ocena"] == "wysoko"
    rng = np.random.default_rng(0)
    s = _seria(np.r_[4 + rng.normal(0, 0.01, 300), 4.0])
    assert sygnal.sygnal(s)["ocena"] == "przecietnie"


def test_progi_oceny():
    assert sygnal.ocena(10) == "nisko"
    assert sygnal.ocena(30) == "raczej_nisko"
    assert sygnal.ocena(50) == "przecietnie"
    assert sygnal.ocena(70) == "raczej_wysoko"
    assert sygnal.ocena(95) == "wysoko"


def test_szereg_percentyli_nie_zaglada_w_przyszlosc():
    s = _seria(np.r_[np.ones(100), 0.5, 2.0])
    p = sygnal.szereg_percentyli(s, dni=90)
    assert p.iloc[-2] == 0.0  # 0.5 to minimum w tamtym dniu, niezaleznie od pozniejszego 2.0
    assert p.iloc[-1] == 100.0
