from datetime import date

import httpx
import pandas as pd

from kursy import nbp

TABELA_A = [
    {
        "table": "A",
        "no": "1/A/NBP/2026",
        "effectiveDate": "2026-12-10",
        "rates": [
            {"currency": "euro", "code": "EUR", "mid": 4.4301},
            {"currency": "bat (Tajlandia)", "code": "THB", "mid": 0.12},
        ],
    }
]
TABELA_C = [
    {
        "table": "C",
        "no": "1/C/NBP/2026",
        "tradingDate": "2026-12-09",
        "effectiveDate": "2026-12-10",
        "rates": [{"currency": "euro", "code": "EUR", "bid": 4.4030, "ask": 4.4920}],
    }
]


def test_okresy_dziela_zakres_na_kawalki_po_93_dni():
    okresy = nbp.okresy(date(2026, 1, 1), date(2026, 12, 31))
    assert okresy[0] == (date(2026, 1, 1), date(2026, 4, 3))
    assert okresy[-1][1] == date(2026, 12, 31)
    assert all((b - a).days <= 92 for a, b in okresy)
    # kawalki sie stykaja, bez dziur i nakladania
    assert all(okresy[i][1].toordinal() + 1 == okresy[i + 1][0].toordinal() for i in range(len(okresy) - 1))


def test_okresy_pusty_gdy_poczatek_po_koncu():
    assert nbp.okresy(date(2026, 2, 1), date(2026, 1, 1)) == []


def test_parsuj_tabele_a_bierze_tylko_wybrane_waluty():
    df = nbp.parsuj_a(TABELA_A, ["EUR"])
    assert list(df.columns) == ["data", "waluta", "kurs"]
    assert df.iloc[0].to_dict() == {"data": pd.Timestamp("2026-12-10"), "waluta": "EUR", "kurs": 4.4301}
    assert len(df) == 1


def test_parsuj_tabele_c_daje_kupno_i_sprzedaz():
    df = nbp.parsuj_c(TABELA_C, ["EUR"])
    assert list(df.columns) == ["data", "waluta", "kupno", "sprzedaz"]
    assert df.iloc[0]["kupno"] == 4.4030 and df.iloc[0]["sprzedaz"] == 4.4920


def _klient(odpowiedz):
    return httpx.Client(transport=httpx.MockTransport(odpowiedz), base_url="https://api.nbp.pl/api")


def test_pobierz_laczy_okresy_i_pomija_404():
    adresy = []

    def odpowiedz(request):
        adresy.append(request.url.path)
        if "2026-01-01" in request.url.path:
            return httpx.Response(404, text="404 NotFound - Not Found - Brak danych")
        return httpx.Response(200, json=TABELA_A)

    df = nbp.pobierz("a", date(2026, 1, 1), date(2026, 6, 30), ["EUR"], klient=_klient(odpowiedz))
    assert adresy[0] == "/api/exchangerates/tables/a/2026-01-01/2026-04-03/"
    assert len(adresy) == 2
    assert len(df) == 1


def test_pobierz_ponawia_po_bledzie_serwera():
    licznik = {"n": 0}

    def odpowiedz(request):
        licznik["n"] += 1
        if licznik["n"] == 1:
            return httpx.Response(503)
        return httpx.Response(200, json=TABELA_C)

    df = nbp.pobierz("c", date(2026, 12, 10), date(2026, 12, 10), ["EUR"], klient=_klient(odpowiedz), pauza=0)
    assert licznik["n"] == 2
    assert len(df) == 1
