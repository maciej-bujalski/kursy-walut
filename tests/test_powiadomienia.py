import json

import httpx
import pandas as pd

from kursy import powiadomienia


def _wpis(data, strona, poziom, haslo, kurs):
    return {"data": data, "waluta": "EUR", "strona": strona, "poziom": poziom, "haslo": haslo, "kurs": kurs, "p_spadku": 50.0}


def test_zmiana_porady_i_przekroczenie_progu():
    d = pd.DataFrame([
        _wpis("2026-12-10", "kupno", "czekaj", "Wstrzymaj się na razie", 4.45),
        _wpis("2026-12-10", "sprzedaz", "teraz", "Teraz", 4.45),
        _wpis("2026-12-11", "kupno", "teraz", "Teraz to dobry moment na wymianę", 4.38),
        _wpis("2026-12-11", "sprzedaz", "teraz", "Teraz", 4.38),
    ])
    w = powiadomienia.wiadomosci(d, {"EUR": {"kupno_ponizej": 4.40, "sprzedaz_powyzej": None}})
    assert len(w) == 2
    assert "Kupujesz EUR: Teraz to dobry moment na wymianę" in w[0]
    assert "4,3800" in w[1] and "poniżej 4,4000" in w[1]


def test_bez_zmian_brak_wiadomosci():
    d = pd.DataFrame([
        _wpis("2026-12-10", "kupno", "czekaj", "W", 4.35),
        _wpis("2026-12-11", "kupno", "czekaj", "W", 4.36),
    ])
    # prog przekroczony juz wczesniej: nie przypominamy codziennie
    assert powiadomienia.wiadomosci(d, {"EUR": {"kupno_ponizej": 4.40}}) == []


def test_wyslij_do_ntfy():
    wyslane = []

    def obsluga(req):
        wyslane.append(json.loads(req.content))
        return httpx.Response(200)

    klient = httpx.Client(transport=httpx.MockTransport(obsluga))
    powiadomienia.wyslij("tajny-temat", ["a", "b"], klient=klient)
    assert wyslane[0]["topic"] == "tajny-temat" and wyslane[0]["message"] == "a\n\nb"


def test_wysyla_tylko_raz_dla_dnia(tmp_path):
    pd.DataFrame([_wpis("2026-12-10", "kupno", "czekaj", "W", 4.45),
                  _wpis("2026-12-11", "kupno", "teraz", "T", 4.38)]).to_csv(tmp_path / "dziennik_porad.csv", index=False)
    wyslane = []
    n1 = powiadomienia.uruchom(tmp_path, {}, "temat", wyslij=lambda t, w: wyslane.append(w))
    n2 = powiadomienia.uruchom(tmp_path, {}, "temat", wyslij=lambda t, w: wyslane.append(w))
    assert (n1, n2) == (1, 0) and len(wyslane) == 1
