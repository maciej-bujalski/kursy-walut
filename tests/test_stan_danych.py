import pandas as pd

from kursy import stan_danych


def _kursy(daty, waluta="EUR", kurs=4.3):
    a = pd.DataFrame({"data": daty, "waluta": waluta, "kurs": kurs})
    c = pd.DataFrame({"data": daty, "waluta": waluta, "kupno": kurs * 0.99, "sprzedaz": kurs * 1.01})
    return a, c


def test_opoznienie_w_sesjach():
    assert stan_danych.opoznienie("2026-12-17", "2026-12-17") == 0
    assert stan_danych.opoznienie("2026-12-11", "2026-12-17") == 4  # pt -> czw: pn, wt, sr, czw
    assert stan_danych.opoznienie("2026-12-12", "2026-12-14") == 1  # sobota -> poniedzialek


def test_zrodla_status_i_kolejnosc():
    daty = pd.bdate_range(end="2026-12-17", periods=30)
    a, c = _kursy(daty)
    cz = {
        "VIXCLS": pd.Series(1.0, index=pd.bdate_range(end="2026-12-16", periods=30)),
        "DEXUSEU": pd.Series(1.1, index=pd.bdate_range(end="2026-12-04", periods=30)),  # 9 sesji: za stare nawet jak na tydzien
        "NBP_REF": pd.Series([5.75, 4.0], index=pd.to_datetime(["2023-01-01", "2026-03-05"])),
    }
    z = {r["klucz"]: r for r in stan_danych.zrodla(a, c, cz)}
    assert z["A"]["status"] == "aktualne" and z["A"]["opoznienie"] == 0 and z["A"]["wierszy"] == 30
    assert z["VIXCLS"]["status"] == "aktualne" and z["VIXCLS"]["opoznienie"] == 1
    assert z["DEXUSEU"]["status"] == "opóźnione"
    assert z["NBP_REF"]["status"] == "przy zmianach" and z["NBP_REF"]["opoznienie"] is None
    assert z["NBP_REF"]["ostatnia"] == "2026-03-05"
    assert "SP500" not in z  # brak serii w danych: pomijam
    assert [r["klucz"] for r in stan_danych.zrodla(a, c, cz)][:2] == ["A", "C"]


def test_kontrole_przechodza_na_czystych_danych():
    a, c = _kursy(pd.bdate_range(end="2026-12-17", periods=30))
    k = stan_danych.kontrole(a, c)
    assert len(k) == 6 and all(r["wynik"] for r in k)


def test_kontrole_wykrywaja_problemy():
    daty = pd.bdate_range(end="2026-12-17", periods=30)
    a, c = _kursy(daty)
    a.loc[10, "kurs"] = 4.3 * 1.08               # skok 8%
    c.loc[3, "kupno"] = c.loc[3, "sprzedaz"] + 0.1  # kupno wyzsze niz sprzedaz
    c = c.drop(index=20)                            # brak dnia w tabeli C
    k = {r["kontrola"]: r for r in stan_danych.kontrole(a, c)}
    assert not k["skoki"]["wynik"] and "8,0%" in k["skoki"]["szczegoly"]
    assert not k["kupno_sprzedaz"]["wynik"]
    assert not k["zgodnosc_dat"]["wynik"] and "1" in k["zgodnosc_dat"]["szczegoly"]
    assert k["duplikaty"]["wynik"] and k["dodatnie"]["wynik"] and k["przerwy"]["wynik"]


def test_najwiekszy_ruch_dnia():
    daty = pd.bdate_range(end="2026-12-17", periods=5)
    a = pd.DataFrame({"data": daty, "waluta": "EUR", "kurs": [4.0, 4.04, 4.0, 3.9, 3.9]})
    r = stan_danych.najwiekszy_ruch(a, "EUR")
    assert r["data"] == daty[3].date().isoformat() and r["zmiana"] == -2.5
