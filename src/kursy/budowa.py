"""Buduje statyczne pliki JSON dla aplikacji: sygnal, prognozy, backtest i analizy dla kazdej waluty.

Uruchamiane codziennie w GitHub Actions po aktualizacji danych:
    uv run python -m kursy.budowa
"""

import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from kursy import analiza, cechy, czynniki, czynnikowe, dane, dziennik, modele, monitoring, porada, sygnal, stan_danych, wplyw, wydarzenia, zmiennosc
from kursy.konfiguracja import HORYZONTY, WALUTY

START_BACKTESTU = "2020-01-01"  # okres oceny: od 2020 (pandemia, wojna, inflacja: rozne rezimy rynku)
KROK = 5  # punkt startu prognozy co 5 sesji (co tydzien)
MODEL_NA_ZYWO = "ridge"  # model czynnikowy do prognozy i wskazania: liniowy, wiec da sie pokazac, co go pcha
NAZWY_MODELI = {**modele.NAZWY, **czynnikowe.NAZWY}


def _zaokr(x: float, miejsca: int = 4) -> float | None:
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), miejsca)


def _przedzialy(x: np.ndarray, srodek: float, h: int) -> dict:
    d80, g80 = modele.przedzial(x, srodek, h, 0.8)
    d95, g95 = modele.przedzial(x, srodek, h, 0.95)
    # prawdopodobienstwo, ze za h sesji kurs bedzie nizszy niz dzis: rozklad zmian przesuniety o prognoze modelu
    p_spadku = float(np.mean(srodek + modele.odchylenia(x, h) < x[-1]) * 100)
    return {"srodek": _zaokr(np.exp(srodek)), "d80": _zaokr(np.exp(d80)), "g80": _zaokr(np.exp(g80)),
            "d95": _zaokr(np.exp(d95)), "g95": _zaokr(np.exp(g95)), "p_spadku": round(p_spadku, 1)}


def _sciezka(x: np.ndarray, zmiany: dict[int, float], h_max: int, przyszle: pd.DatetimeIndex) -> list:
    """Sciezka prognozy dzien po dniu: zmiany z modeli dla kolejnych horyzontow, liniowo pomiedzy nimi."""
    hs = [0, *zmiany]
    es = [0.0, *zmiany.values()]
    punkty = []
    for h in range(1, h_max + 1):
        s = x[-1] + float(np.interp(h, hs, es))
        d80, g80 = modele.przedzial(x, s, h, 0.8)
        d95, g95 = modele.przedzial(x, s, h, 0.95)
        punkty.append([przyszle[h - 1].date().isoformat()] + [_zaokr(np.exp(v)) for v in (s, d80, g80, d95, g95)])
    return punkty


def oblicz(a: pd.DataFrame, c: pd.DataFrame, cz: dict, kod: str, nazwa: str,
           start_backtestu: str, krok: int) -> tuple[dict, pd.DataFrame]:
    """Wszystko dla jednej waluty: slownik do JSON i pelna tabela prognoz z backtestu (do eksportu)."""
    s = a[a["waluta"] == kod].set_index("data")["kurs"].sort_index()
    eurpln = a[a["waluta"] == "EUR"].set_index("data")["kurs"].sort_index()
    x = np.log(s.to_numpy())
    daty = s.index
    start = int(daty.searchsorted(pd.Timestamp(start_backtestu)))
    hs = list(HORYZONTY)

    tabela_cech = cechy.zbuduj(s, eurpln, cz, kod)
    wyniki = modele.backtest(x, daty, hs, start=start, krok=krok)
    wyniki_cz, dzienne = czynnikowe.backtest(s, tabela_cech, hs, start=start, krok=krok)
    wszystkie = pd.concat([wyniki, wyniki_cz], ignore_index=True)
    podsum = modele.podsumuj(wszystkie, krok).merge(modele.istotnosc(wszystkie, krok), on=["model", "h"])

    # prognoza na zywo: model nauczony na wszystkim, co juz wiadomo
    ostatni = len(x) - 1
    zmiany, model21 = {}, None
    for h in hs:
        m = czynnikowe.naucz(tabela_cech, cechy.cel(s, h), ostatni, h, MODEL_NA_ZYWO)
        zmiany[h] = float(m.predict(tabela_cech.iloc[[-1]])[0])
        if h == 21:
            model21 = m
    przyszle = pd.bdate_range(daty[-1] + pd.Timedelta(days=1), periods=max(hs))
    prognozy = [{"h": h, "etykieta": HORYZONTY[h], "data": przyszle[h - 1].date().isoformat(),
                 "model": MODEL_NA_ZYWO, "zmiana": round(zmiany[h] * 100, 2),
                 **_przedzialy(x, x[-1] + zmiany[h], h)} for h in hs]

    wklady = czynnikowe.wklady(model21, tabela_cech.iloc[[-1]]) * 100
    wartosci = tabela_cech.iloc[-1]
    p21 = next(p for p in prognozy if p["h"] == 21)

    cw = c[c["waluta"] == kod].set_index("data").sort_index()
    rok_c = cw[cw.index > cw.index[-1] - pd.Timedelta(days=365)]
    m = analiza.marza(rok_c)
    ewaluacja = s[s.index >= pd.Timestamp(start_backtestu)]
    lista_czynnikow = [{"cecha": k, "wklad": _zaokr(v, 3), "wartosc": _zaokr(wartosci[k], 4)}
                       for k, v in wklady.sort_values(key=np.abs, ascending=False).items()]
    pozycja = sygnal.sygnal(s)["pozycja"]
    regula = {st: analiza.ocena_reguly(s, dzienne[(MODEL_NA_ZYWO, 21)], 21, st, start_backtestu)
              for st in ("kupno", "sprzedaz")}
    wynik = {
        "kod": kod,
        "nazwa": nazwa,
        "historia": {"daty": [d.date().isoformat() for d in daty], "kurs": [_zaokr(v) for v in s]},
        "tabela_c": {"daty": [d.date().isoformat() for d in rok_c.index],
                     "kupno": [_zaokr(v) for v in rok_c["kupno"]],
                     "sprzedaz": [_zaokr(v) for v in rok_c["sprzedaz"]],
                     "marza": _zaokr(m.iloc[-1], 2), "marza_srednia": _zaokr(m.mean(), 2)},
        "sygnal": sygnal.sygnal(s),
        "prognozy": prognozy,
        "sciezki": {
            "krotka": {"model": MODEL_NA_ZYWO, "punkty": _sciezka(x, zmiany, 21, przyszle)},
            "dluga": {"model": MODEL_NA_ZYWO, "punkty": _sciezka(x, zmiany, 252, przyszle)},
        },
        "wskazanie": {
            "h": 21,
            "zmiana": p21["zmiana"],
            "p_spadku": p21["p_spadku"],
            "regula_kupno": regula["kupno"],
            "regula_sprzedaz": regula["sprzedaz"],
            "czynniki": lista_czynnikow,
        },
        "porady": [porada.porada(st, kod, pozycja, p21["p_spadku"], regula[st], (p21["d80"], p21["g80"]))
                   for st in ("kupno", "sprzedaz")],
        "rynek": porada.rynek(kod, lista_czynnikow),
        "backtest": [{k: (_zaokr(v, 6) if isinstance(v, float) else v) for k, v in r.items()}
                     for r in podsum.to_dict("records")],
        "backtest_okres": {"od": wyniki["data_prognozy"].min().date().isoformat(),
                           "do": wyniki["data_prognozy"].max().date().isoformat(),
                           "punkty": int(wyniki["data_prognozy"].nunique()), "krok": krok},
        "analizy": {
            "dni_tygodnia": analiza.dni_tygodnia(ewaluacja),
            "strategia_kupno": analiza.ocena_strategii(s, 21, 20, "kupno", start_backtestu),
            "strategia_sprzedaz": analiza.ocena_strategii(s, 21, 80, "sprzedaz", start_backtestu),
            "czesci_kupno": analiza.ocena_czesci(s, 4, 5, "kupno", start_backtestu),
            "czesci_sprzedaz": analiza.ocena_czesci(s, 4, 5, "sprzedaz", start_backtestu),
        },
    }
    return wynik, wszystkie


def zbuduj(katalog_danych: Path, wyjscie: Path, waluty: dict[str, str] = WALUTY,
           start_backtestu: str = START_BACKTESTU, krok: int = KROK) -> None:
    a = dane.wczytaj(katalog_danych, "a")
    c = dane.wczytaj(katalog_danych, "c")
    cz = czynniki.wczytaj(katalog_danych)
    wyjscie = Path(wyjscie)
    wyjscie.mkdir(parents=True, exist_ok=True)
    lista = []
    for kod, nazwa in waluty.items():
        w, _ = oblicz(a, c, cz, kod, nazwa, start_backtestu, krok)
        # dziennik porad: zapis dzisiejszej porady i rozliczenie tych sprzed miesiaca
        h = w["historia"]
        dziennik.dopisz(katalog_danych, h["daty"][-1], kod, w["porady"], h["kurs"][-1], w["wskazanie"]["p_spadku"])
        kurs = pd.Series(h["kurs"], index=pd.to_datetime(h["daty"]))
        wpisy, podsum = dziennik.rozlicz(dziennik.wczytaj(katalog_danych), kurs, kod, h=w["wskazanie"]["h"])
        w["dziennik"] = {"wpisy": wpisy, "podsumowanie": podsum}
        # monitoring prognoz: zapis dzisiejszych przedzialow i rozliczenie tych, ktorym minal horyzont
        x = np.log(np.asarray(h["kurs"], dtype=float))
        for p in w["prognozy"]:
            if p["h"] in monitoring.HORYZONTY:  # przedzial mieszany obok zwyklego: test na nowych danych
                d, g = zmiennosc.przedzial_mieszany(x, float(np.log(p["srodek"])), p["h"], 0.8)
                p.update({"d80m": _zaokr(np.exp(d)), "g80m": _zaokr(np.exp(g))})
        monitoring.dopisz(katalog_danych, h["daty"][-1], kod, h["kurs"][-1], w["prognozy"])
        w["monitoring"] = monitoring.rozlicz(monitoring.wczytaj(katalog_danych), kurs, kod)
        w["wplyw"] = wplyw.analiza(kurs, cz)  # co rusza kursem: regresja tygodniowa na czynniki rynkowe
        w["decyzje"] = wydarzenia.analiza(kurs, cz)  # reakcja kursu na decyzje RPP, EBC i Fed
        w["zmiennosc"] = zmiennosc.analiza(kurs, start_backtestu, krok)  # nerwowosc rynku i kalibracja przedzialow
        (wyjscie / f"{kod}.json").write_text(json.dumps(w, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
        kurs = w["historia"]["kurs"]
        lista.append({"kod": kod, "nazwa": nazwa, "kurs": kurs[-1],
                      "zmiana": _zaokr((kurs[-1] / kurs[-2] - 1) * 100, 2),
                      "ocena": w["sygnal"]["ocena"], "pozycja": w["sygnal"]["pozycja"]})
    indeks = {
        "aktualizacja": a["data"].max().date().isoformat(),
        "wygenerowano": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "waluty": lista,
        "horyzonty": {str(h): e for h, e in HORYZONTY.items()},
        "modele": NAZWY_MODELI,
        "stan_danych": stan_danych.analiza(a, c, cz, list(waluty)),  # swiezosc zrodel i kontrole jakosci
    }
    (wyjscie / "index.json").write_text(json.dumps(indeks, ensure_ascii=False, indent=1))


def main() -> None:
    zbuduj(Path("dane"), Path("web/public/dane"))
    print("Zapisano web/public/dane")


if __name__ == "__main__":
    main()
