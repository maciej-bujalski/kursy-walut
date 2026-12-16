"""Monitoring prognoz na zywo: zapis dzisiejszych prognoz i rozliczenie, gdy minie ich horyzont.

Backtest sprawdza model na historii, ktora byla znana przy jego budowie. Ten dziennik sprawdza prognozy
zapisane, zanim byl znany wynik: czy kurs zmiescil sie w przedziale 80% i 95% oraz czy model mylil sie
mniej niz prognoza naiwna (kurs jak dzis).
"""

from pathlib import Path

import pandas as pd

PLIK = "dziennik_prognoz.csv"
KOLUMNY = ["data", "waluta", "h", "model", "kurs", "srodek", "d80", "g80", "d95", "g95", "d80m", "g80m"]
# d80m, g80m: przedzial 80% mieszany (zmiennosc biezaca + srednia, kursy.zmiennosc), zapisywany od 16.12.2026,
# zeby sprawdzic go na danych, ktorych nie widzialem przy wyborze wagi
HORYZONTY = (1, 5, 21)  # dzien, tydzien, miesiac: dluzsze czekalyby na wynik miesiacami


def wczytaj(katalog: Path) -> pd.DataFrame:
    p = Path(katalog) / PLIK
    if not p.exists():
        return pd.DataFrame(columns=KOLUMNY)
    return pd.read_csv(p, dtype={"data": str})


def dopisz(katalog: Path, data: str, waluta: str, kurs: float, prognozy: list[dict]) -> None:
    d = wczytaj(katalog)
    nowe = pd.DataFrame([{"data": data, "waluta": waluta, "h": p["h"], "model": p["model"], "kurs": kurs,
                          **{k: p[k] for k in ("srodek", "d80", "g80", "d95", "g95")},
                          "d80m": p.get("d80m"), "g80m": p.get("g80m")}
                         for p in prognozy if p["h"] in HORYZONTY])
    klucz = ["data", "waluta", "h"]
    if len(d):
        d = d.merge(nowe[klucz], on=klucz, how="left", indicator=True)
        d = d[d["_merge"] == "left_only"].drop(columns="_merge")
        d = pd.concat([d, nowe], ignore_index=True)
    else:
        d = nowe
    d.sort_values(klucz).to_csv(Path(katalog) / PLIK, index=False)


def rozlicz(d: pd.DataFrame, kurs: pd.Series, waluta: str) -> dict:
    """Dla kazdego horyzontu: ile prognoz rozliczono, pokrycie przedzialow (%) i sredni blad (%) modelu i naiwnego."""
    w = d[d["waluta"] == waluta]
    indeks = {dt.date().isoformat(): i for i, dt in enumerate(kurs.index)}
    wynik = []
    for h in HORYZONTY:
        wiersze = w[w["h"] == h]
        w80 = w95 = 0
        mieszane = []
        bledy, naiwne = [], []
        czeka = 0
        for r in wiersze.itertuples():
            i = indeks.get(r.data)
            if i is None or i + h >= len(kurs):
                czeka += 1
                continue
            fakt = float(kurs.iloc[i + h])
            w80 += int(r.d80 <= fakt <= r.g80)
            w95 += int(r.d95 <= fakt <= r.g95)
            d80m, g80m = getattr(r, "d80m", None), getattr(r, "g80m", None)
            if d80m is not None and g80m is not None and pd.notna(d80m) and pd.notna(g80m):
                mieszane.append(d80m <= fakt <= g80m)
            bledy.append(abs(r.srodek / fakt - 1))
            naiwne.append(abs(r.kurs / fakt - 1))
        n = len(bledy)
        wynik.append({
            "h": h, "ocenione": n, "czeka": czeka,
            "pokrycie80": round(w80 / n * 100, 1) if n else None,
            "pokrycie95": round(w95 / n * 100, 1) if n else None,
            "pokrycie80_mieszany": round(sum(mieszane) / len(mieszane) * 100, 1) if mieszane else None,
            "mape": round(sum(bledy) / n * 100, 2) if n else None,
            "mape_naiwny": round(sum(naiwne) / n * 100, 2) if n else None,
        })
    return {"od": str(w["data"].min()) if len(w) else None, "horyzonty": wynik}
