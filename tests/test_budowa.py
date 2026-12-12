import json

import numpy as np
import pandas as pd

from kursy import budowa


def _dane(tmp_path, n=1800):
    daty = pd.bdate_range(end="2026-12-11", periods=n)
    rng = np.random.default_rng(7)
    kurs = 4.3 * np.exp(np.cumsum(rng.normal(0, 0.003, n)))
    a = pd.DataFrame({"data": daty, "waluta": "EUR", "kurs": kurs.round(4)})
    c = pd.DataFrame({"data": daty, "waluta": "EUR", "kupno": (kurs * 0.99).round(4),
                      "sprzedaz": (kurs * 1.01).round(4)})
    a.to_csv(tmp_path / "kursy_a.csv", index=False)
    c.to_csv(tmp_path / "kursy_c.csv", index=False)


def test_buduje_indeks_i_plik_waluty(tmp_path):
    _dane(tmp_path)
    wyjscie = tmp_path / "web"
    budowa.zbuduj(tmp_path, wyjscie, waluty={"EUR": "euro"}, start_backtestu="2023-01-01", krok=20)
    indeks = json.loads((wyjscie / "index.json").read_text())
    assert indeks["aktualizacja"] == "2026-12-11"
    assert indeks["waluty"][0]["kod"] == "EUR"
    eur = json.loads((wyjscie / "EUR.json").read_text())
    assert len(eur["historia"]["daty"]) == len(eur["historia"]["kurs"]) == 1800
    assert eur["sygnal"]["ocena"] in {"nisko", "raczej_nisko", "przecietnie", "raczej_wysoko", "wysoko"}
    p = eur["prognozy"][0]
    assert p["d95"] <= p["d80"] <= p["srodek"] <= p["g80"] <= p["g95"]
    assert 0 <= p["p_spadku"] <= 100
    assert len(eur["sciezki"]["krotka"]["punkty"]) == 21
    assert len(eur["sciezki"]["dluga"]["punkty"]) == 252
    assert {"model", "h", "mae", "mape", "wzgledem_naiwnego", "p_dm"} <= set(eur["backtest"][0])
    assert eur["backtest_okres"]["od"] >= "2023-01-01"
