"""Cechy (zmienne objasniajace) dla modeli czynnikowych. Kazda liczona tylko z danych do dnia t.

Pomysl ekonomiczny za kazda grupa:
- ped i odchylenie od sredniej: kursy maja krotkie trendy i czasem wracaja do sredniej;
- zmiennosc: w nerwowych okresach zloty zwykle slabnie;
- roznica stop (Polska minus zagranica): wyzsze stopy w Polsce przyciagaja kapital (carry trade);
- VIX: strach na rynkach swiatowych = ucieczka z walut rynkow wschodzacych, takich jak zloty;
- ropa i dolar: zloty jest wrazliwy na globalny cykl i sile dolara;
- EUR/PLN: wspolna "sila zlotego", wazna takze dla kursow innych walut.
"""

import numpy as np
import pandas as pd

from kursy.czynniki import SERIE_FRED, STOPA_ZAGRANICZNA, na_dzien

KOLUMNY = [
    "ped_5", "ped_21", "ped_63", "ped_252",
    "odchylenie_63", "odchylenie_252", "zmiennosc_21",
    "roznica_stop", "zmiana_roznicy_63",
    "vix", "zmiana_vix_21", "ropa_21", "eurusd_21", "obligacje_usa_21",
    "eurpln_21",
]


def zbuduj(kurs: pd.Series, eurpln: pd.Series, czynniki: dict[str, pd.Series], waluta: str) -> pd.DataFrame:
    x = np.log(kurs)
    daty = kurs.index
    c = pd.DataFrame(index=daty)
    for h in (5, 21, 63, 252):
        c[f"ped_{h}"] = x - x.shift(h)
    c["odchylenie_63"] = x - x.rolling(63).mean()
    c["odchylenie_252"] = x - x.rolling(252).mean()
    c["zmiennosc_21"] = x.diff().rolling(21).std()

    def czynnik(nazwa: str) -> pd.Series:
        return na_dzien(czynniki[nazwa], daty, opoznienie_dni=1, miesieczna=SERIE_FRED.get(nazwa, False))

    polska = na_dzien(czynniki["NBP_REF"], daty)  # stopa NBP obowiazuje od znanej z gory daty
    c["roznica_stop"] = polska - czynnik(STOPA_ZAGRANICZNA[waluta])
    c["zmiana_roznicy_63"] = c["roznica_stop"] - c["roznica_stop"].shift(63)
    vix = np.log(czynnik("VIXCLS"))
    c["vix"] = vix
    c["zmiana_vix_21"] = vix - vix.shift(21)
    c["ropa_21"] = np.log(czynnik("DCOILBRENTEU")).diff(21)
    c["eurusd_21"] = np.log(czynnik("DEXUSEU")).diff(21)
    c["obligacje_usa_21"] = czynnik("DGS10").diff(21)
    c["eurpln_21"] = np.log(eurpln.reindex(daty)).diff(21)
    return c[KOLUMNY]


def cel(kurs: pd.Series, h: int) -> pd.Series:
    """Zmiana logarytmu kursu za h sesji (to przewiduje model); NaN tam, gdzie przyszlosci jeszcze nie ma."""
    x = np.log(kurs)
    return x.shift(-h) - x
