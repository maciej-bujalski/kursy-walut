from kursy import porada

REG = {"roznica": -0.14, "trafnosc": 0.59, "czekanie": 0.3, "zawsze_czekaj": 0.07, "n": 1735}


def test_kupujacy_wstrzymaj_gdy_drogo_i_model_widzi_spadek():
    p = porada.porada("kupno", "EUR", pozycja=90, p_spadku=70, regula=REG, zakres80=(4.36, 4.53))
    assert p["poziom"] == "czekaj"
    assert p["haslo"] == "Wstrzymaj się na razie"
    assert any("drogie" in z for z in p["powody"])


def test_kupujacy_teraz_gdy_tanio_i_model_widzi_wzrost():
    p = porada.porada("kupno", "USD", pozycja=10, p_spadku=35, regula=REG, zakres80=(4.0, 4.2))
    assert p["haslo"] == "Teraz to dobry moment na wymianę"


def test_sprzedajacy_odwrotnie_i_sygnaly_sprzeczne_daja_czesciami():
    assert porada.porada("sprzedaz", "EUR", 90, 70, REG, (4.3, 4.5))["poziom"] == "teraz"  # drogo i spadek: sprzedaj
    assert porada.porada("sprzedaz", "EUR", 90, 30, REG, (4.3, 4.5))["poziom"] == "czesciami"
    assert porada.porada("sprzedaz", "EUR", 90, 50, REG, (4.3, 4.5))["haslo"] == "Raczej teraz"


def test_zdania_o_rynku():
    zd = porada.rynek("EUR", [{"cecha": "roznica_stop", "wklad": -0.2, "wartosc": 1.5},
                              {"cecha": "vix", "wklad": 0.2, "wartosc": 3.27}])
    assert "wyższe niż w strefie euro" in zd[0] and "1,50" in zd[0]
    assert "nerwowo" in zd[1] and "w górę" in zd[1]


def test_odmiana_dolara():
    p = porada.porada("kupno", "USD", pozycja=90, p_spadku=50, regula=REG, zakres80=(4.0, 4.2))
    assert "dolar jest teraz drogi" in p["powody"][0]
    assert porada.rynek("USD", [{"cecha": "ped_21", "wklad": 0.1, "wartosc": 0.04}])[0].startswith("Kurs dolara wzrósł")
