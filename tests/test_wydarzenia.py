import numpy as np
import pandas as pd
import pytest

from kursy import wydarzenia


def test_decyzje_z_dat_obowiazywania_i_dnia_reakcji():
    sesje = pd.bdate_range("2022-07-01", "2022-10-31")
    nbp = pd.Series([6.0, 6.5, 6.75], index=pd.to_datetime(["2022-06-09", "2022-07-08", "2022-09-08"]))
    ebc = pd.Series([-0.5, 0.0, 0.0, 0.75], index=pd.to_datetime(["2022-07-26", "2022-07-27", "2022-07-28", "2022-09-14"]))
    fed = pd.Series([1.75, 2.5, 2.5], index=pd.to_datetime(["2022-07-27", "2022-07-28", "2022-07-29"]))
    d = wydarzenia.decyzje({"NBP_REF": nbp, "ECBDFR": ebc, "DFEDTARU": fed}, sesje)
    nbp_d = d[d["bank"] == "NBP"]
    assert nbp_d["data"].dt.date.astype(str).tolist() == ["2022-07-08", "2022-09-08"]   # pierwszy wiersz to stan, nie decyzja
    assert nbp_d["kierunek"].tolist() == ["podwyzka", "podwyzka"]
    assert nbp_d["zmiana"].tolist() == [0.5, 0.25]
    # EBC oglasza w czwartek po fixingu, stopa obowiazuje od srody: reakcja w piatek po ogloszeniu
    assert d[d["bank"] == "EBC"]["data"].dt.date.astype(str).tolist() == ["2022-07-22", "2022-09-09"]
    # Fed oglasza wieczorem, stopa obowiazuje od nastepnego dnia: to pierwszy fixing po decyzji
    assert d[d["bank"] == "Fed"]["data"].dt.date.astype(str).tolist() == ["2022-07-28"]


def test_sciezka_wzgledem_dnia_przed_reakcja():
    daty = pd.bdate_range("2024-01-01", periods=60)
    kurs = pd.Series(4.0, index=daty)
    kurs.iloc[30:] = 4.04                                   # skok w dniu reakcji (pozycja 30)
    s = wydarzenia.sciezka(kurs, daty[30], przed=5, po=10)
    assert len(s) == 16 and s[4] == pytest.approx(0.0)       # dzien -1 to punkt odniesienia
    assert s[5] == pytest.approx(100 * np.log(1.01))
    assert wydarzenia.sciezka(kurs, daty[55], przed=5, po=10) is None   # za malo danych po decyzji


def test_badanie_srednia_sciezka_i_przedzial():
    daty = pd.bdate_range("2015-01-01", periods=900)
    rng = np.random.default_rng(5)
    kurs = pd.Series(4 * np.exp(np.cumsum(rng.normal(0, 0.001, 900))), index=daty)
    zdarzenia = []
    for i in range(50, 850, 80):                              # 10 podwyzek, po kazdej kurs spada o ok. 1%
        kurs.iloc[i:] *= 0.99
        zdarzenia.append({"bank": "NBP", "data": daty[i], "kierunek": "podwyzka", "zmiana": 0.25})
    wynik = wydarzenia.badanie(kurs, pd.DataFrame(zdarzenia), przed=10, po=20)
    g = next(x for x in wynik if x["bank"] == "NBP" and x["kierunek"] == "podwyzka")
    assert g["n"] == 10
    assert len(g["srednia"]) == len(g["dol"]) == len(g["gora"]) == 31
    assert g["reakcja"] == pytest.approx(-1.0, abs=0.15) and g["p_reakcja"] < 0.001
    assert all(d <= s <= u for d, s, u in zip(g["dol"], g["srednia"], g["gora"]))
    assert g["ostatnia"] == daty[770].date().isoformat()


def test_bez_skrajnych_pomija_dwa_najwieksze_ruchy():
    w = wydarzenia._bez_skrajnych(np.array([7.2, 6.4, 1.0, -1.0, 0.5, -0.5, 0.2]))
    assert w["po_bez_skrajnych"] == pytest.approx(0.04, abs=1e-3) and w["p_bez_skrajnych"] > 0.5
    assert wydarzenia._bez_skrajnych(np.array([1.0, 2.0, 3.0]))["po_bez_skrajnych"] is None
