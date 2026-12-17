import numpy as np
import pandas as pd

from kursy import szansa_progu


def test_szansa_liczy_odsetek_drog_jak_aplikacja():
    # ten sam przypadek co w web/src/progi.test.ts: polowa okien dotyka progu
    kurs = np.array([4 if i % 2 == 0 else 4 * 1.01 for i in range(200)])
    assert szansa_progu.szansa(kurs, 4.04 * 1.005, h=2, dol=False) == 0.5


def test_kalibracja_ma_wiersze_dla_horyzontow_i_stanow_rynku():
    rng = np.random.default_rng(3)
    daty = pd.bdate_range(end="2026-12-11", periods=900)
    kurs = pd.Series(4 * np.exp(np.cumsum(rng.normal(0, 0.004, 900))), index=daty)
    k = szansa_progu.kalibracja(kurs, start=600, krok=20, horyzonty=(5, 21))
    assert set(k["h"]) == {5, 21}
    assert {"razem"} <= set(k["grupa"])
    assert ((k["przewidywana"] >= 0) & (k["przewidywana"] <= 1)).all()
    # na losowym spacerze bez zmian zmiennosci szansa powinna byc w miare trafna
    razem = k[k["grupa"] == "razem"]
    assert (abs(razem["przewidywana"] - razem["faktyczna"]) < 0.1).all()
