"""Powiadomienia na telefon (ntfy): zmiana porady albo przekroczenie progu kursu ustawionego w alerty.json.

Wysyla tylko raz dla danego dnia danych (znacznik w dane/powiadomienia.txt), wiec popoludniowy
przebieg workflow nie powtarza porannej wiadomosci. Temat ntfy jest w sekrecie NTFY_TEMAT:
kto zna temat, ten widzi wiadomosci, dlatego nie ma go w repo.

    NTFY_TEMAT=... uv run python -m kursy.powiadomienia
"""

import json
import os
from pathlib import Path

import httpx
import pandas as pd

from kursy import dziennik

ZNACZNIK = "powiadomienia.txt"
ADRES_APLIKACJI = "https://maciej-bujalski.github.io/kursy-walut/"
STRONY = {"kupno": "Kupujesz", "sprzedaz": "Sprzedajesz"}


def _l(x: float) -> str:
    return f"{x:.4f}".replace(".", ",")


def wiadomosci(d: pd.DataFrame, progi: dict) -> list[str]:
    """Co zmienilo sie miedzy dwoma ostatnimi dniami w dzienniku."""
    zmiany, alarmy = [], []
    for waluta, w in d.groupby("waluta", sort=True):
        daty = sorted(w["data"].unique())
        if len(daty) < 2:
            continue
        teraz, wczesniej = w[w["data"] == daty[-1]], w[w["data"] == daty[-2]]
        for r in teraz.itertuples():
            stary = wczesniej[wczesniej["strona"] == r.strona]
            if len(stary) and stary["poziom"].iloc[0] != r.poziom:
                zmiany.append(f"{STRONY[r.strona]} {waluta}: {r.haslo} (kurs {_l(r.kurs)} zł).")
        k1, k0 = float(teraz["kurs"].iloc[0]), float(wczesniej["kurs"].iloc[0])
        p = progi.get(waluta, {})
        if p.get("kupno_ponizej") is not None and k0 >= p["kupno_ponizej"] > k1:
            alarmy.append(f"{waluta} kosztuje {_l(k1)} zł: spadł poniżej {_l(p['kupno_ponizej'])} zł (Twój próg zakupu).")
        if p.get("sprzedaz_powyzej") is not None and k0 <= p["sprzedaz_powyzej"] < k1:
            alarmy.append(f"{waluta} kosztuje {_l(k1)} zł: wzrósł powyżej {_l(p['sprzedaz_powyzej'])} zł (Twój próg sprzedaży).")
    return zmiany + alarmy


def wyslij(temat: str, teksty: list[str], klient: httpx.Client | None = None) -> None:
    klient = klient or httpx.Client(timeout=20)
    odp = klient.post("https://ntfy.sh/", json={"topic": temat, "title": "Kursy walut",
                                                 "message": "\n\n".join(teksty), "click": ADRES_APLIKACJI})
    odp.raise_for_status()


def uruchom(katalog: Path, progi: dict, temat: str, wyslij=wyslij) -> int:
    d = dziennik.wczytaj(katalog)
    if d.empty:
        return 0
    ostatni = str(d["data"].max())
    znacznik = Path(katalog) / ZNACZNIK
    if znacznik.exists() and znacznik.read_text().strip() >= ostatni:
        return 0
    teksty = wiadomosci(d, progi)
    if teksty and temat:
        wyslij(temat, teksty)
    znacznik.write_text(ostatni + "\n")
    return len(teksty)


def main() -> None:
    plik = Path("alerty.json")
    progi = json.loads(plik.read_text()) if plik.exists() else {}
    temat = os.environ.get("NTFY_TEMAT", "")
    n = uruchom(Path("dane"), progi, temat)
    print(f"Powiadomienia: {n}" + ("" if temat else " (brak NTFY_TEMAT, nic nie wyslano)"))


if __name__ == "__main__":
    main()
