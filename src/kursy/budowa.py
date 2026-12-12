"""Buduje statyczne pliki JSON dla aplikacji: sygnal, prognozy, backtest i analizy dla kazdej waluty.

Uruchamiane codziennie w GitHub Actions po aktualizacji danych:
    uv run python -m kursy.budowa
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from kursy import analiza, dane, modele, sygnal
from kursy.konfiguracja import HORYZONTY, WALUTY

START_BACKTESTU = "2020-01-01"  # okres oceny: od 2020 (pandemia, wojna, inflacja: rozne rezimy rynku)
KROK = 5  # punkt startu prognozy co 5 sesji (co tydzien)


def _zaokr(x: float, miejsca: int = 4) -> float:
    return round(float(x), miejsca)


def _prognoza(x: np.ndarray, nazwa: str, h: int) -> dict:
    srodek = modele.MODELE[nazwa](x, h)[h - 1]
    d80, g80 = modele.przedzial(x, srodek, h, 0.8)
    d95, g95 = modele.przedzial(x, srodek, h, 0.95)
    # prawdopodobienstwo, ze za h dni kurs bedzie nizszy niz dzis
    p_spadku = float(np.mean(srodek + modele.odchylenia(x, h) < x[-1]) * 100)
    return {"srodek": np.exp(srodek), "d80": np.exp(d80), "g80": np.exp(g80),
            "d95": np.exp(d95), "g95": np.exp(g95), "p_spadku": round(p_spadku, 1)}


def _sciezka(x: np.ndarray, nazwa: str, h_max: int, daty_przyszle: pd.DatetimeIndex) -> dict:
    srodki = modele.MODELE[nazwa](x, h_max)
    punkty = []
    for h in range(1, h_max + 1):
        s = srodki[h - 1]
        d80, g80 = modele.przedzial(x, s, h, 0.8)
        d95, g95 = modele.przedzial(x, s, h, 0.95)
        punkty.append([daty_przyszle[h - 1].date().isoformat()] +
                      [_zaokr(np.exp(v)) for v in (s, d80, g80, d95, g95)])
    return {"model": nazwa, "punkty": punkty}


def waluta(a: pd.DataFrame, c: pd.DataFrame, kod: str, nazwa: str, start_backtestu: str, krok: int) -> dict:
    s = a[a["waluta"] == kod].set_index("data")["kurs"].sort_index()
    x = np.log(s.to_numpy())
    daty = s.index
    start = int(daty.searchsorted(pd.Timestamp(start_backtestu)))
    wyniki = modele.backtest(x, daty, list(HORYZONTY), start=start, krok=krok)
    podsum = modele.podsumuj(wyniki).merge(modele.istotnosc(wyniki, krok), on=["model", "h"])

    przyszle = pd.bdate_range(daty[-1] + pd.Timedelta(days=1), periods=max(HORYZONTY))
    prognozy = []
    for h, etykieta in HORYZONTY.items():
        nazwa_modelu = modele.wybierz(podsum, h)
        prognozy.append({"h": h, "etykieta": etykieta, "data": przyszle[h - 1].date().isoformat(),
                         "model": nazwa_modelu, **{k: (_zaokr(v) if k != "p_spadku" else v)
                                                   for k, v in _prognoza(x, nazwa_modelu, h).items()}})

    cw = c[c["waluta"] == kod].set_index("data").sort_index()
    rok_c = cw[cw.index > cw.index[-1] - pd.Timedelta(days=365)]
    m = analiza.marza(rok_c)
    ewaluacja = s[s.index >= pd.Timestamp(start_backtestu)]
    return {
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
            "krotka": _sciezka(x, modele.wybierz(podsum, 21), 21, przyszle),
            "dluga": _sciezka(x, modele.wybierz(podsum, 252), 252, przyszle),
        },
        "backtest": [{k: (_zaokr(v, 6) if isinstance(v, float) else v) for k, v in r.items()}
                     for r in podsum.to_dict("records")],
        "backtest_okres": {"od": wyniki["data_prognozy"].min().date().isoformat(),
                           "do": wyniki["data_prognozy"].max().date().isoformat(),
                           "punkty": int(wyniki["data_prognozy"].nunique()), "krok": krok},
        "analizy": {
            "dni_tygodnia": analiza.dni_tygodnia(ewaluacja),
            "strategia_kupno": analiza.ocena_strategii(s, 21, 20, "kupno", start_backtestu),
            "strategia_sprzedaz": analiza.ocena_strategii(s, 21, 80, "sprzedaz", start_backtestu),
        },
    }


def zbuduj(katalog_danych: Path, wyjscie: Path, waluty: dict[str, str] = WALUTY,
           start_backtestu: str = START_BACKTESTU, krok: int = KROK) -> None:
    a = dane.wczytaj(katalog_danych, "a")
    c = dane.wczytaj(katalog_danych, "c")
    wyjscie = Path(wyjscie)
    wyjscie.mkdir(parents=True, exist_ok=True)
    lista = []
    for kod, nazwa in waluty.items():
        w = waluta(a, c, kod, nazwa, start_backtestu, krok)
        (wyjscie / f"{kod}.json").write_text(json.dumps(w, ensure_ascii=False, separators=(",", ":")))
        kurs = w["historia"]["kurs"]
        lista.append({"kod": kod, "nazwa": nazwa, "kurs": kurs[-1],
                      "zmiana": _zaokr((kurs[-1] / kurs[-2] - 1) * 100, 2),
                      "ocena": w["sygnal"]["ocena"], "pozycja": w["sygnal"]["pozycja"]})
    indeks = {
        "aktualizacja": a["data"].max().date().isoformat(),
        "wygenerowano": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "waluty": lista,
        "horyzonty": {str(h): e for h, e in HORYZONTY.items()},
        "modele": modele.NAZWY,
    }
    (wyjscie / "index.json").write_text(json.dumps(indeks, ensure_ascii=False, indent=1))


def main() -> None:
    zbuduj(Path("dane"), Path("web/public/dane"))
    print("Zapisano web/public/dane")


if __name__ == "__main__":
    main()
