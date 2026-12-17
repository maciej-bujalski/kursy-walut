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


WPLYW = {
    "regresja": {"r2": 0.2, "n": 750, "od": "2023-01-02", "do": "2026-12-11", "wspolczynniki": [
        {"czynnik": "sp500", "opis": "Akcje w USA (S&P 500)", "jednostka": "%", "beta": -0.06, "sd": 2.0,
         "efekt_sd": -0.12, "efekt_od": -0.2, "efekt_do": -0.04, "p": 0.005}]},
    "rozklad": {"od": "2026-11-13", "do": "2026-12-11", "tygodnie": 4, "zmiana": -0.5, "reszta": -0.3,
                "czynniki": [{"czynnik": "sp500", "opis": "Akcje w USA (S&P 500)", "jednostka": "%", "ruch": 3.0, "wklad": -0.2}]},
    "korelacje": [{"czynnik": "sp500", "opis": "Akcje w USA (S&P 500)", "rok": -0.3, "piec_lat": -0.4,
                   "kroczaca": {"daty": ["2026-12-04", "2026-12-11"], "wartosci": [-0.31, -0.29]}}],
}
DECYZJE = {"przed": 1, "po": 1, "grupy": [
    {"bank": "Fed", "opis": "Fed", "kierunek": "obniżka", "n": 5, "srednia": [0.0, 0.1, 0.3], "dol": [-0.1, 0.0, 0.1],
     "gora": [0.1, 0.2, 0.5], "reakcja": 0.1, "p_reakcja": 0.5, "po_miesiacu": 0.3, "p_po": 0.04,
     "po_bez_skrajnych": 0.1, "p_bez_skrajnych": 0.2}]}
ZMIENNOSC = {"teraz": 4.7, "percentyl": 50.0, "rezim": "przeciętnie", "mediana": 5.0,
             "seria": {"daty": ["2026-12-04", "2026-12-11"], "wartosci": [4.6, 4.7]},
             "kalibracja": [{"h": 5, "rezim": "razem", "n": 100, "pokrycie_stale": 0.82, "pokrycie_skalowane": 0.84,
                             "pokrycie_mieszane": 0.8, "szerokosc_stala": 3.0, "szerokosc_skalowana": 3.1,
                             "szerokosc_mieszana": 2.9}]}


def test_tabele_analiz_sa_dlugie_i_plaskie():
    t = eksport.tabele_analiz("EUR", WPLYW, DECYZJE, ZMIENNOSC)
    assert t["czynniki_efekty"] == [{"waluta": "EUR", "czynnik": "sp500", "opis": "Akcje w USA (S&P 500)",
                                     "jednostka": "%", "beta": -0.06, "ruch_1sd": 2.0, "efekt_proc": -0.12,
                                     "efekt_od": -0.2, "efekt_do": -0.04, "p": 0.005, "r2": 0.2,
                                     "korelacja_rok": -0.3, "korelacja_5lat": -0.4}]
    # rozklad: czynniki plus reszta, suma wkladow = zmiana kursu
    r = t["czynniki_rozklad"]
    assert [w["czynnik"] for w in r] == ["sp500", "reszta"]
    assert abs(sum(w["wklad_proc"] for w in r) - (-0.5)) < 1e-9
    assert t["korelacje"][1] == {"waluta": "EUR", "czynnik": "sp500", "data": "2026-12-11", "korelacja": -0.29}
    s = t["decyzje_sciezki"]
    assert [w["dzien"] for w in s] == [-1, 0, 1]
    assert s[2] == {"waluta": "EUR", "bank": "Fed", "kierunek": "obniżka", "dzien": 1,
                    "srednia_proc": 0.3, "dol_proc": 0.1, "gora_proc": 0.5}
    assert t["decyzje"][0]["po_miesiacu_proc"] == 0.3 and t["decyzje"][0]["n"] == 5
    assert t["zmiennosc"][1] == {"waluta": "EUR", "data": "2026-12-11", "zmiennosc_roczna_proc": 4.7}
    k = t["kalibracja"]
    assert {w["metoda"] for w in k} == {"stały", "skalowany", "mieszany"}
    assert next(w for w in k if w["metoda"] == "mieszany")["pokrycie_proc"] == 80.0


def test_tabele_analiz_bez_danych_sa_puste():
    t = eksport.tabele_analiz("EUR", None, None, ZMIENNOSC)
    assert t["czynniki_efekty"] == t["decyzje"] == t["decyzje_sciezki"] == []
    assert len(t["zmiennosc"]) == 2


def test_eksport_zapisuje_tez_analizy_z_naglowkami(tmp_path):
    _dane(tmp_path, n=1700)
    wyjscie = tmp_path / "eksport"
    eksport.eksportuj(tmp_path, wyjscie, waluty={"EUR": "euro"}, start_backtestu="2023-01-01", krok=20)
    for nazwa in eksport.KOLUMNY_ANALIZ:
        df = pd.read_csv(wyjscie / f"{nazwa}.csv", sep=";", decimal=",")
        assert list(df.columns) == eksport.KOLUMNY_ANALIZ[nazwa]
    assert len(pd.read_csv(wyjscie / "zmiennosc.csv", sep=";", decimal=",")) > 50
