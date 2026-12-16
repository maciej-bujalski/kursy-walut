"""Jak kurs reagowal na decyzje o stopach procentowych: RPP (NBP), EBC i Fed (badanie zdarzen).

Dla kazdej zmiany stopy od 2012 r. biore sciezke kursu od 10 sesji przed do 20 sesji po pierwszym
fixingu NBP, ktory mogl juz uwzglednic decyzje (dzien 0). Punktem odniesienia jest dzien -1.

Dzien 0 dla kazdego banku (szczegoly w BANKI):
- RPP oglasza decyzje po fixingu, a stopa obowiazuje od nastepnego dnia: dzien 0 = data obowiazywania;
- EBC oglasza w czwartek o 14:15 (po fixingu), a stopa depozytowa obowiazuje od srody za 6 dni:
  dzien 0 = data obowiazywania - 5 dni (piatek po ogloszeniu);
- Fed oglasza wieczorem czasu polskiego, gorna granica przedzialu obowiazuje od nastepnego dnia: dzien 0 = ta data.

Ograniczenia: rynek czesto przewiduje decyzje, wiec kurs reaguje glownie na zaskoczenia, a nie na sama zmiane;
decyzje w seriach (np. podwyzki co miesiac w 2022 r.) maja nakladajace sie okna, wiec przedzialy sa optymistyczne.
"""

import numpy as np
import pandas as pd
from scipy import stats

# bank -> (seria, przesuniecie w dniach od daty obowiazywania do pierwszego fixingu po ogloszeniu)
BANKI: dict[str, tuple[str, int]] = {"NBP": ("NBP_REF", 0), "EBC": ("ECBDFR", -5), "Fed": ("DFEDTARU", 0)}
OPISY = {"NBP": "RPP (NBP)", "EBC": "EBC", "Fed": "Fed"}
PRZED, PO = 10, 20


def decyzje(czynniki: dict[str, pd.Series], sesje: pd.DatetimeIndex) -> pd.DataFrame:
    """Zmiany stop z dniem reakcji kursu (pierwsza sesja NBP, ktora mogla uwzglednic decyzje)."""
    wiersze = []
    for bank, (seria, przesuniecie) in BANKI.items():
        if seria not in czynniki:
            continue
        s = czynniki[seria].dropna().sort_index()
        zmiany = s.diff()
        for data, zmiana in zmiany[(zmiany != 0) & zmiany.notna()].items():
            i = sesje.searchsorted(data + pd.Timedelta(days=przesuniecie))
            if i >= len(sesje):
                continue
            wiersze.append({"bank": bank, "data": sesje[i], "kierunek": "podwyzka" if zmiana > 0 else "obnizka",
                            "zmiana": round(float(zmiana), 2)})
    return pd.DataFrame(wiersze, columns=["bank", "data", "kierunek", "zmiana"])


def sciezka(kurs: pd.Series, data: pd.Timestamp, przed: int = PRZED, po: int = PO) -> list[float] | None:
    """Zmiana kursu w % (log) od dnia -przed do +po wzgledem dnia -1; None, gdy brakuje danych."""
    i = kurs.index.get_loc(data)
    if i - przed < 1 or i + po >= len(kurs):
        return None
    baza = kurs.iloc[i - 1]
    return [float(v) for v in 100 * np.log(kurs.iloc[i - przed:i + po + 1].to_numpy() / baza)]


def badanie(kurs: pd.Series, zdarzenia: pd.DataFrame, przed: int = PRZED, po: int = PO) -> list[dict]:
    """Srednia sciezka kursu po decyzjach kazdego banku, osobno dla podwyzek i obnizek, z przedzialem 90%."""
    wynik = []
    for (bank, kierunek), g in zdarzenia.groupby(["bank", "kierunek"], sort=False):
        sciezki, daty = [], []
        for data in g["data"]:
            if data in kurs.index and (s := sciezka(kurs, data, przed, po)) is not None:
                sciezki.append(s)
                daty.append(data)
        n = len(sciezki)
        if n < 2:
            continue
        m = np.array(sciezki)
        srednia = m.mean(axis=0)
        polowa = stats.t.ppf(0.95, n - 1) * m.std(axis=0, ddof=1) / np.sqrt(n)
        dzien0, koniec = m[:, przed], m[:, -1]
        wynik.append({
            "bank": bank, "opis": OPISY[bank], "kierunek": kierunek, "n": n,
            "od": min(daty).date().isoformat(), "ostatnia": max(daty).date().isoformat(),
            "srednia": [round(float(v), 3) for v in srednia],
            "dol": [round(float(v), 3) for v in srednia - polowa],
            "gora": [round(float(v), 3) for v in srednia + polowa],
            "reakcja": round(float(dzien0.mean()), 3), "p_reakcja": round(float(stats.ttest_1samp(dzien0, 0).pvalue), 4),
            "po_miesiacu": round(float(koniec.mean()), 3), "p_po": round(float(stats.ttest_1samp(koniec, 0).pvalue), 4),
            **_bez_skrajnych(koniec),
        })
    return wynik


def _bez_skrajnych(koniec: np.ndarray, ile: int = 2) -> dict:
    """Test odpornosci: wynik po usunieciu `ile` decyzji z najwiekszym ruchem kursu (np. marzec 2020)."""
    if len(koniec) < ile + 4:
        return {"po_bez_skrajnych": None, "p_bez_skrajnych": None}
    reszta = koniec[np.argsort(np.abs(koniec))[:-ile]]
    return {"po_bez_skrajnych": round(float(reszta.mean()), 3),
            "p_bez_skrajnych": round(float(stats.ttest_1samp(reszta, 0).pvalue), 4)}


def analiza(kurs: pd.Series, czynniki: dict[str, pd.Series]) -> dict | None:
    zdarzenia = decyzje(czynniki, kurs.index)
    if zdarzenia.empty:
        return None
    grupy = badanie(kurs, zdarzenia)
    return {"przed": PRZED, "po": PO, "grupy": grupy} if grupy else None
