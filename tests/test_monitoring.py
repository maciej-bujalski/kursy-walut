import pandas as pd

from kursy import monitoring


def _prognoza(h, srodek, d80, g80, d95, g95, model="ridge"):
    return {"h": h, "srodek": srodek, "d80": d80, "g80": g80, "d95": d95, "g95": g95, "model": model}


def test_dopisz_zapisuje_wybrane_horyzonty_i_nadpisuje_dzien(tmp_path):
    p = [_prognoza(1, 4.0, 3.9, 4.1, 3.8, 4.2), _prognoza(5, 4.0, 3.9, 4.1, 3.8, 4.2), _prognoza(63, 4.0, 3.5, 4.5, 3.4, 4.6)]
    monitoring.dopisz(tmp_path, "2026-12-10", "EUR", 4.0, p)
    monitoring.dopisz(tmp_path, "2026-12-10", "EUR", 4.01, p)
    d = monitoring.wczytaj(tmp_path)
    assert sorted(d["h"].tolist()) == [1, 5]          # 63 sesji poza monitoringiem
    assert d["kurs"].tolist() == [4.01, 4.01]


def test_rozlicz_pokrycie_i_blad_wzgledem_naiwnego():
    daty = pd.bdate_range("2026-01-01", periods=6)
    kurs = pd.Series([4.0, 4.05, 4.2, 4.0, 4.0, 4.0], index=daty)
    dz = lambda i: daty[i].date().isoformat()
    d = pd.DataFrame([
        # h=1 z dnia 0: wynik 4,05 w przedziale 80% (4,0-4,1)
        {"data": dz(0), "waluta": "EUR", "h": 1, "model": "ridge", "kurs": 4.0, "srodek": 4.04, "d80": 4.0, "g80": 4.1, "d95": 3.9, "g95": 4.2},
        # h=1 z dnia 1: wynik 4,2 poza 80% (4,0-4,1), w 95% (3,9-4,3)
        {"data": dz(1), "waluta": "EUR", "h": 1, "model": "ridge", "kurs": 4.05, "srodek": 4.05, "d80": 4.0, "g80": 4.1, "d95": 3.9, "g95": 4.3},
        # h=1 z ostatniego dnia: jeszcze czeka
        {"data": dz(5), "waluta": "EUR", "h": 1, "model": "ridge", "kurs": 4.0, "srodek": 4.0, "d80": 3.9, "g80": 4.1, "d95": 3.8, "g95": 4.2},
        {"data": dz(0), "waluta": "USD", "h": 1, "model": "ridge", "kurs": 3.0, "srodek": 3.0, "d80": 2.9, "g80": 3.1, "d95": 2.8, "g95": 3.2},
    ])
    wynik = monitoring.rozlicz(d, kurs, "EUR")
    assert wynik["od"] == dz(0)
    h1 = next(x for x in wynik["horyzonty"] if x["h"] == 1)
    assert h1["ocenione"] == 2 and h1["czeka"] == 1
    assert h1["pokrycie80"] == 50.0 and h1["pokrycie95"] == 100.0
    # blad modelu: |4,04/4,05-1| i |4,05/4,2-1|; naiwny: |4,0/4,05-1| i |4,05/4,2-1|
    assert h1["mape"] == round((abs(4.04 / 4.05 - 1) + abs(4.05 / 4.2 - 1)) / 2 * 100, 2)
    assert h1["mape_naiwny"] == round((abs(4.0 / 4.05 - 1) + abs(4.05 / 4.2 - 1)) / 2 * 100, 2)
    h5 = next(x for x in wynik["horyzonty"] if x["h"] == 5)
    assert h5["ocenione"] == 0 and h5["pokrycie80"] is None


def test_rozlicz_pusty_dziennik():
    kurs = pd.Series([4.0], index=pd.bdate_range("2026-01-01", periods=1))
    wynik = monitoring.rozlicz(pd.DataFrame(columns=monitoring.KOLUMNY), kurs, "EUR")
    assert wynik["od"] is None and all(x["ocenione"] == 0 for x in wynik["horyzonty"])


def test_przedzial_mieszany_zapisywany_i_rozliczany(tmp_path):
    daty = pd.bdate_range("2026-01-01", periods=4)
    kurs = pd.Series([4.0, 4.05, 4.2, 4.0], index=daty)
    p = [{**_prognoza(1, 4.0, 3.9, 4.1, 3.8, 4.2), "d80m": 4.0, "g80m": 4.1}]
    monitoring.dopisz(tmp_path, daty[0].date().isoformat(), "EUR", 4.0, p)
    monitoring.dopisz(tmp_path, daty[1].date().isoformat(), "EUR", 4.05, [{**_prognoza(1, 4.05, 4.0, 4.3, 3.9, 4.4), "d80m": 4.0, "g80m": 4.1}])
    h1 = monitoring.rozlicz(monitoring.wczytaj(tmp_path), kurs, "EUR")["horyzonty"][0]
    assert h1["pokrycie80"] == 100.0 and h1["pokrycie80_mieszany"] == 50.0   # 4,05 w obu; 4,2 tylko w zwyklym


def test_stare_wpisy_bez_przedzialu_mieszanego():
    daty = pd.bdate_range("2026-01-01", periods=3)
    kurs = pd.Series([4.0, 4.05, 4.1], index=daty)
    d = pd.DataFrame([{"data": daty[0].date().isoformat(), "waluta": "EUR", "h": 1, "model": "ridge", "kurs": 4.0,
                       "srodek": 4.0, "d80": 3.9, "g80": 4.1, "d95": 3.8, "g95": 4.2}])
    h1 = monitoring.rozlicz(d, kurs, "EUR")["horyzonty"][0]
    assert h1["ocenione"] == 1 and h1["pokrycie80_mieszany"] is None
