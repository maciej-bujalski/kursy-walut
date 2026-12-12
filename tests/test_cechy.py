import numpy as np
import pandas as pd

from kursy import cechy


def _dane(n=600):
    daty = pd.bdate_range("2020-01-01", periods=n)
    rng = np.random.default_rng(1)
    kurs = pd.Series(4 * np.exp(np.cumsum(rng.normal(0, 0.004, n))), index=daty)
    eurpln = kurs * 1.1
    stale = pd.Series(1.0, index=pd.bdate_range("2019-01-01", periods=n + 400))
    czynniki = {k: stale * (i + 1) for i, k in enumerate(
        ["ECBDFR", "VIXCLS", "DCOILBRENTEU", "DEXUSEU", "DGS10", "NBP_REF"])}
    return kurs, eurpln, czynniki


def test_kolumny_cech():
    kurs, eurpln, cz = _dane()
    x = cechy.zbuduj(kurs, eurpln, cz, "EUR")
    assert list(x.columns) == cechy.KOLUMNY
    assert x.index.equals(kurs.index)
    assert x.iloc[300:].notna().all().all()


def test_roznica_stop_to_polska_minus_zagraniczna():
    kurs, eurpln, cz = _dane()
    x = cechy.zbuduj(kurs, eurpln, cz, "EUR")
    assert x["roznica_stop"].iloc[-1] == 6.0 - 1.0


def test_cechy_nie_zagladaja_w_przyszlosc():
    kurs, eurpln, cz = _dane()
    pelne = cechy.zbuduj(kurs, eurpln, cz, "EUR")
    uciete = cechy.zbuduj(kurs.iloc[:400], eurpln.iloc[:400], cz, "EUR")
    pd.testing.assert_frame_equal(pelne.iloc[:400], uciete)


def test_cel_to_zmiana_logarytmu_za_h_sesji():
    kurs = pd.Series([1.0, 2.0, 4.0], index=pd.bdate_range("2020-01-01", periods=3))
    y = cechy.cel(kurs, 1)
    assert np.isclose(y.iloc[0], np.log(2)) and np.isnan(y.iloc[-1])
