import numpy as np
import pandas as pd

from kursy import analiza


def test_dni_tygodnia_wykrywa_tani_poniedzialek():
    daty = pd.bdate_range("2024-01-01", periods=500)
    kurs = pd.Series(np.where(daty.day_of_week == 0, 3.96, 4.0), index=daty)
    wynik = analiza.dni_tygodnia(kurs)
    assert len(wynik) == 5
    assert wynik[0]["dzien"] == "poniedziałek"
    assert wynik[0]["odchylenie"] < -0.5 < wynik[1]["odchylenie"]


def test_strategia_czekania_na_niski_kurs():
    # kurs faluje: czekanie na dolek daje srednio nizszy kurs niz zakup pierwszego dnia
    daty = pd.bdate_range("2020-01-01", periods=400)
    kurs = pd.Series(4 + 0.1 * np.sin(np.arange(400) / 3), index=daty)
    w = analiza.ocena_strategii(kurs, okno=21, prog=20, strona="kupno", od="2020-06-01")
    assert w["roznica"] < 0
    assert 0.5 < w["lepiej"] <= 1.0
    assert w["n"] > 100


def test_strategia_dla_sprzedajacego_odwraca_kierunek():
    daty = pd.bdate_range("2020-01-01", periods=400)
    kurs = pd.Series(4 + 0.1 * np.sin(np.arange(400) / 3), index=daty)
    w = analiza.ocena_strategii(kurs, okno=21, prog=80, strona="sprzedaz", od="2020-06-01")
    assert w["roznica"] > 0 and w["lepiej"] > 0.5


def test_marza_kantoru_nbp_w_procentach():
    c = pd.DataFrame({"kupno": [4.0, 4.0], "sprzedaz": [4.08, 4.12]},
                     index=pd.bdate_range("2026-01-01", periods=2))
    assert np.allclose(analiza.marza(c).to_numpy(), [1.98, 2.96], atol=0.01)


def test_regula_kup_albo_czekaj_wedlug_prognozy():
    daty = pd.bdate_range("2020-01-01", periods=300)
    kurs = pd.Series(4 + 0.1 * np.sin(np.arange(300) / 5), index=daty)
    # idealna prognoza: znak przyszlej zmiany za 21 sesji
    prognoza = np.log(kurs).shift(-21) - np.log(kurs)
    w = analiza.ocena_reguly(kurs, prognoza, h=21, strona="kupno", od="2020-01-01")
    assert w["roznica"] < 0 and w["trafnosc"] == 1.0
    assert 0 < w["czekanie"] < 1
    s = analiza.ocena_reguly(kurs, prognoza, h=21, strona="sprzedaz", od="2020-01-01")
    assert s["roznica"] > 0


def test_ocena_czesci_zmniejsza_najgorsze_przypadki():
    import numpy as np
    import pandas as pd
    from kursy.analiza import ocena_czesci

    rng = np.random.default_rng(0)
    daty = pd.bdate_range("2019-01-01", periods=800)
    kurs = pd.Series(4 * np.exp(np.cumsum(rng.normal(0, 0.004, 800))), index=daty)
    w = ocena_czesci(kurs, czesci=4, co=5, strona="kupno", od="2019-06-01")
    assert w["n"] > 500
    assert w["najgorsze_czesciami"] < w["najgorsze_jednorazowo"]
    assert abs(w["srednio_czesciami"]) < 0.5
