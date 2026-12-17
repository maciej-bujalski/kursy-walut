"""Eksport tabel do Power BI (CSV: srednik, przecinek dziesietny, UTF-8 z BOM, jak lubi polski Excel/Power BI).

    uv run python -m kursy.eksport   ->   eksport/*.csv
"""

from pathlib import Path

import pandas as pd

from kursy import analiza, budowa, czynniki, dane, wplyw, wydarzenia, zmiennosc
from kursy.konfiguracja import WALUTY


# tabele analiz w ukladzie "dlugim" (jeden wiersz = jedna obserwacja), wygodnym do wykresow w Power BI
KOLUMNY_ANALIZ: dict[str, list[str]] = {
    "czynniki_efekty": ["waluta", "czynnik", "opis", "jednostka", "beta", "ruch_1sd", "efekt_proc", "efekt_od",
                        "efekt_do", "p", "r2", "korelacja_rok", "korelacja_5lat"],
    "czynniki_rozklad": ["waluta", "od", "do", "czynnik", "opis", "ruch", "wklad_proc"],
    "korelacje": ["waluta", "czynnik", "data", "korelacja"],
    "decyzje": ["waluta", "bank", "kierunek", "n", "od", "ostatnia", "reakcja_proc", "p_reakcja",
                "po_miesiacu_proc", "p_po", "po_bez_skrajnych_proc", "p_bez_skrajnych"],
    "decyzje_sciezki": ["waluta", "bank", "kierunek", "dzien", "srednia_proc", "dol_proc", "gora_proc"],
    "zmiennosc": ["waluta", "data", "zmiennosc_roczna_proc"],
    "kalibracja": ["waluta", "h", "rezim", "rezim_kolejnosc", "metoda", "n", "pokrycie_proc", "szerokosc_proc"],
}
METODY = {"stały": ("pokrycie_stale", "szerokosc_stala"), "skalowany": ("pokrycie_skalowane", "szerokosc_skalowana"),
          "mieszany": ("pokrycie_mieszane", "szerokosc_mieszana")}
REZIM_KOLEJNOSC = {"spokojny": 1, "przecietny": 2, "nerwowy": 3, "razem": 4}  # do "Sortuj według kolumny"


def tabele_analiz(kod: str, wpl: dict | None, dec: dict | None, zm: dict | None) -> dict[str, list[dict]]:
    """Splaszcza wyniki z wplyw, wydarzenia i zmiennosc (te same, co w aplikacji) do tabel pod Power BI."""
    t: dict[str, list[dict]] = {n: [] for n in KOLUMNY_ANALIZ}
    if wpl:
        reg, roz = wpl["regresja"], wpl["rozklad"]
        kor = {k["czynnik"]: k for k in wpl["korelacje"]}
        for w in reg["wspolczynniki"]:
            k = kor.get(w["czynnik"], {})
            t["czynniki_efekty"].append({
                "waluta": kod, "czynnik": w["czynnik"], "opis": w["opis"], "jednostka": w["jednostka"],
                "beta": w["beta"], "ruch_1sd": w["sd"], "efekt_proc": w["efekt_sd"], "efekt_od": w["efekt_od"],
                "efekt_do": w["efekt_do"], "p": w["p"], "r2": reg["r2"],
                "korelacja_rok": k.get("rok"), "korelacja_5lat": k.get("piec_lat")})
        okres = {"waluta": kod, "od": roz["od"], "do": roz["do"]}
        t["czynniki_rozklad"] = [{**okres, "czynnik": c["czynnik"], "opis": c["opis"], "ruch": c["ruch"],
                                  "wklad_proc": c["wklad"]} for c in roz["czynniki"]]
        t["czynniki_rozklad"].append({**okres, "czynnik": "reszta", "opis": "Pozostałe (nie wyjaśnione czynnikami)",
                                      "ruch": None, "wklad_proc": roz["reszta"]})
        t["korelacje"] = [{"waluta": kod, "czynnik": k["czynnik"], "data": d, "korelacja": v}
                          for k in wpl["korelacje"] for d, v in zip(k["kroczaca"]["daty"], k["kroczaca"]["wartosci"])]
    if dec:
        for g in dec["grupy"]:
            klucz = {"waluta": kod, "bank": g["bank"], "kierunek": g["kierunek"]}
            t["decyzje"].append({**klucz, "n": g["n"], "od": g.get("od"), "ostatnia": g.get("ostatnia"),
                                 "reakcja_proc": g["reakcja"], "p_reakcja": g["p_reakcja"],
                                 "po_miesiacu_proc": g["po_miesiacu"], "p_po": g["p_po"],
                                 "po_bez_skrajnych_proc": g["po_bez_skrajnych"], "p_bez_skrajnych": g["p_bez_skrajnych"]})
            t["decyzje_sciezki"] += [{**klucz, "dzien": i - dec["przed"], "srednia_proc": s, "dol_proc": d, "gora_proc": u}
                                     for i, (s, d, u) in enumerate(zip(g["srednia"], g["dol"], g["gora"]))]
    if zm:
        t["zmiennosc"] = [{"waluta": kod, "data": d, "zmiennosc_roczna_proc": v}
                          for d, v in zip(zm["seria"]["daty"], zm["seria"]["wartosci"])]
        t["kalibracja"] = [{"waluta": kod, "h": r["h"], "rezim": r["rezim"],
                            "rezim_kolejnosc": REZIM_KOLEJNOSC[r["rezim"]], "metoda": m, "n": r["n"],
                            "pokrycie_proc": round(r[p] * 100, 1), "szerokosc_proc": r[s]}
                           for r in zm["kalibracja"] for m, (p, s) in METODY.items()]
    return t


def _zapisz(df: pd.DataFrame, plik: Path) -> None:
    df.to_csv(plik, sep=";", decimal=",", index=False, encoding="utf-8-sig")


def eksportuj(katalog_danych: Path, wyjscie: Path, waluty: dict[str, str] = WALUTY,
              start_backtestu: str = budowa.START_BACKTESTU, krok: int = budowa.KROK) -> None:
    wyjscie = Path(wyjscie)
    wyjscie.mkdir(parents=True, exist_ok=True)
    a = dane.wczytaj(katalog_danych, "a")
    c = dane.wczytaj(katalog_danych, "c")
    cz = czynniki.wczytaj(katalog_danych)
    kursy = a[a["waluta"].isin(waluty)].merge(c, on=["data", "waluta"], how="left")
    kursy["marza_proc"] = analiza.marza(kursy).round(4)
    _zapisz(kursy, wyjscie / "kursy.csv")
    _zapisz(pd.DataFrame({"waluta": list(waluty), "nazwa": list(waluty.values())}), wyjscie / "waluty.csv")

    sygnaly, prognozy, backtesty, szczegoly = [], [], [], []
    analizy: dict[str, list[dict]] = {n: [] for n in KOLUMNY_ANALIZ}
    for kod, nazwa in waluty.items():
        w, wyn = budowa.oblicz(a, c, cz, kod, nazwa, start_backtestu, krok)
        s = w["sygnal"]
        sygnaly.append({"waluta": kod, "data": s["data"], "kurs": s["kurs"], "pozycja": s["pozycja"], "ocena": s["ocena"],
                        **{f"percentyl_{d}": o["percentyl"] for d, o in s["okna"].items()},
                        **{f"odchylenie_{d}_proc": o["odchylenie"] for d, o in s["okna"].items()}})
        prognozy += [{"waluta": kod, **p} for p in w["prognozy"]]
        backtesty += [{"waluta": kod, **r} for r in w["backtest"]]
        szczegoly.append(wyn.assign(waluta=kod))  # kazda prognoza z backtestu: "prognoza a rzeczywistosc"
        h = w["historia"]
        kurs = pd.Series(h["kurs"], index=pd.to_datetime(h["daty"]))
        for nazwa_t, wiersze in tabele_analiz(kod, wplyw.analiza(kurs, cz), wydarzenia.analiza(kurs, cz),
                                              zmiennosc.analiza(kurs, start_backtestu, krok)).items():
            analizy[nazwa_t] += wiersze
    _zapisz(pd.DataFrame(sygnaly), wyjscie / "sygnal.csv")
    _zapisz(pd.DataFrame(prognozy), wyjscie / "prognozy.csv")
    _zapisz(pd.DataFrame(backtesty), wyjscie / "backtest.csv")
    szczegoly = pd.concat(szczegoly)
    liczbowe = szczegoly.select_dtypes("number").columns
    szczegoly[liczbowe] = szczegoly[liczbowe].round(6)
    _zapisz(szczegoly, wyjscie / "backtest_prognozy.csv")
    for nazwa_t, kolumny in KOLUMNY_ANALIZ.items():
        _zapisz(pd.DataFrame(analizy[nazwa_t], columns=kolumny), wyjscie / f"{nazwa_t}.csv")


def main() -> None:
    eksportuj(Path("dane"), Path("eksport"))
    print("Zapisano eksport/*.csv")


if __name__ == "__main__":
    main()
