import pandas as pd

from kursy import eksport
from tests.test_budowa import _dane


def test_eksport_zapisuje_tabele_do_power_bi(tmp_path):
    _dane(tmp_path, n=1700)
    wyjscie = tmp_path / "eksport"
    eksport.eksportuj(tmp_path, wyjscie, waluty={"EUR": "euro"}, start_backtestu="2023-01-01", krok=20)
    pliki = {p.name for p in wyjscie.iterdir()}
    assert {"kursy.csv", "sygnal.csv", "prognozy.csv", "backtest.csv", "backtest_prognozy.csv", "waluty.csv"} <= pliki
    kursy = pd.read_csv(wyjscie / "kursy.csv", sep=";", decimal=",")
    assert {"data", "waluta", "kurs", "kupno", "sprzedaz", "marza_proc"} <= set(kursy.columns)
    tekst = (wyjscie / "backtest.csv").read_text(encoding="utf-8-sig")
    assert ";" in tekst.splitlines()[0]
