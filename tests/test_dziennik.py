import pandas as pd

from kursy import dziennik


def _porady(kupno="czekaj", sprzedaz="teraz"):
    return [{"strona": "kupno", "poziom": kupno, "haslo": "K"}, {"strona": "sprzedaz", "poziom": sprzedaz, "haslo": "S"}]


def test_dopisz_tworzy_i_nadpisuje_ten_sam_dzien(tmp_path):
    dziennik.dopisz(tmp_path, "2026-12-10", "EUR", _porady(), 4.40, 60.0)
    dziennik.dopisz(tmp_path, "2026-12-10", "EUR", _porady("teraz"), 4.41, 40.0)
    dziennik.dopisz(tmp_path, "2026-12-11", "EUR", _porady(), 4.42, 70.0)
    d = dziennik.wczytaj(tmp_path)
    assert len(d) == 4
    dzien = d[(d["data"] == "2026-12-10") & (d["strona"] == "kupno")]
    assert dzien["poziom"].tolist() == ["teraz"] and dzien["kurs"].tolist() == [4.41]


def test_rozlicz_po_h_sesjach():
    daty = pd.bdate_range("2026-01-01", periods=30)
    kurs = pd.Series([4.0] * 5 + [3.9] * 25, index=daty)  # po 5. sesji kurs spada
    d = pd.DataFrame([
        {"data": daty[0].date().isoformat(), "waluta": "EUR", "strona": "kupno", "poziom": "czekaj", "haslo": "W", "kurs": 4.0, "p_spadku": 60.0},
        {"data": daty[0].date().isoformat(), "waluta": "EUR", "strona": "sprzedaz", "poziom": "czekaj", "haslo": "W", "kurs": 4.0, "p_spadku": 60.0},
        {"data": daty[1].date().isoformat(), "waluta": "EUR", "strona": "kupno", "poziom": "czesciami", "haslo": "B", "kurs": 4.0, "p_spadku": 50.0},
        {"data": daty[25].date().isoformat(), "waluta": "EUR", "strona": "kupno", "poziom": "teraz", "haslo": "T", "kurs": 3.9, "p_spadku": 40.0},
    ])
    wpisy, podsumowanie = dziennik.rozlicz(d, kurs, "EUR", h=21)
    pierwszy = wpisy[-1]  # najnowsze na poczatku
    assert pierwszy["zmiana"] == -2.5 and pierwszy["trafna"] is True       # kupujacy czekal, kurs spadl
    assert wpisy[-2]["trafna"] is False                                    # sprzedajacy czekal, kurs spadl
    assert wpisy[-3]["trafna"] is None                                     # "czesciami" nie jest oceniane
    assert wpisy[0]["kurs_po"] is None and wpisy[0]["trafna"] is None      # jeszcze nie minelo 21 sesji
    assert podsumowanie == {"ocenione": 2, "trafne": 1, "czeka": 1}
