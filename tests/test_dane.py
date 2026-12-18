from datetime import date

import pandas as pd

from kursy import dane


def _df(wiersze, kolumny=("data", "waluta", "kurs")):
    df = pd.DataFrame(wiersze, columns=list(kolumny))
    df["data"] = pd.to_datetime(df["data"])
    return df


def test_scal_nowsze_wygrywa_i_sortuje():
    stare = _df([("2026-01-02", "EUR", 4.0), ("2026-01-05", "EUR", 4.1)])
    nowe = _df([("2026-01-05", "EUR", 4.2), ("2026-01-06", "EUR", 4.3)])
    wynik = dane.scal(stare, nowe)
    assert list(wynik["kurs"]) == [4.0, 4.2, 4.3]


def test_sprawdz_wykrywa_duplikaty_ujemne_i_skoki():
    df = _df(
        [
            ("2026-01-02", "EUR", 4.0),
            ("2026-01-02", "EUR", 4.0),
            ("2026-01-05", "EUR", -1.0),
            ("2026-01-06", "EUR", 4.0),
            ("2026-01-07", "EUR", 5.0),
        ]
    )
    problemy = " | ".join(dane.sprawdz(df))
    assert "duplikat" in problemy
    assert "niedodatni" in problemy
    assert "skok" in problemy


def test_sprawdz_wykrywa_dluga_przerwe_i_akceptuje_czyste_dane():
    czyste = _df([("2026-01-02", "EUR", 4.0), ("2026-01-05", "EUR", 4.01)])
    assert dane.sprawdz(czyste) == []
    dziura = _df([("2026-01-02", "EUR", 4.0), ("2026-02-02", "EUR", 4.01)])
    assert any("przerwa" in p for p in dane.sprawdz(dziura))


def test_sprawdz_tabele_c_wymaga_kupna_ponizej_sprzedazy():
    df = _df([("2026-01-02", "EUR", 4.5, 4.4)], ("data", "waluta", "kupno", "sprzedaz"))
    assert any("kupno" in p for p in dane.sprawdz(df))


def test_aktualizuj_pobiera_od_dnia_po_ostatnim(tmp_path):
    _df([("2026-12-09", "EUR", 4.0)]).to_csv(tmp_path / "kursy_a.csv", index=False)
    wywolania = []

    def pobierz(typ, od, do, waluty):
        wywolania.append((typ, od, do))
        if typ == "a":
            return _df([("2026-12-10", "EUR", 4.1)])
        return _df([("2026-12-10", "EUR", 4.0, 4.2)], ("data", "waluta", "kupno", "sprzedaz"))

    raport = dane.aktualizuj(tmp_path, date(2026, 12, 11), pobierz=pobierz, waluty=["EUR"])
    assert wywolania[0] == ("a", date(2026, 12, 10), date(2026, 12, 11))
    assert wywolania[1][1] == date(2012, 1, 2)  # tabeli C jeszcze nie ma: cala historia
    a = dane.wczytaj(tmp_path, "a")
    assert list(a["kurs"]) == [4.0, 4.1]
    assert raport["a"]["nowe"] == 1


def test_skok_potwierdzony_druga_tabela_nie_blokuje_aktualizacji():
    # prawdziwy krach: kurs sredni (A) i kupno/sprzedaz (C, dzien pozniej) skacza o 8% w te sama strone
    a = _df([("2026-03-02", "EUR", 4.0), ("2026-03-03", "EUR", 4.32), ("2026-03-04", "EUR", 4.33)])
    c = _df([("2026-03-02", "EUR", 3.96, 4.04), ("2026-03-03", "EUR", 3.97, 4.05), ("2026-03-04", "EUR", 4.28, 4.36)],
            kolumny=("data", "waluta", "kupno", "sprzedaz"))
    assert dane.potwierdzone_skoki(a, c) == {("EUR", "2026-03-03")}
    assert dane.potwierdzone_skoki(c, a) == {("EUR", "2026-03-04")}
    assert dane.sprawdz(a, dane.ZNANE_SKOKI | dane.potwierdzone_skoki(a, c)) == []


def test_skok_tylko_w_jednej_tabeli_to_nadal_blad_danych():
    a = _df([("2026-03-02", "EUR", 4.0), ("2026-03-03", "EUR", 4.32), ("2026-03-04", "EUR", 4.01)])
    c = _df([("2026-03-02", "EUR", 3.96, 4.04), ("2026-03-03", "EUR", 3.97, 4.05), ("2026-03-04", "EUR", 3.97, 4.05)],
            kolumny=("data", "waluta", "kupno", "sprzedaz"))
    assert dane.potwierdzone_skoki(a, c) == set()
    assert any("skok" in p for p in dane.sprawdz(a, dane.ZNANE_SKOKI | dane.potwierdzone_skoki(a, c)))
