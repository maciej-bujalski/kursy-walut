"""Stale projektu: lista walut, poczatek historii, horyzonty prognoz."""

from datetime import date

# Kod waluty -> nazwa po polsku. Kolejna waluta = kolejna linijka (musi byc w tabeli A i C NBP)
# oraz stopa jej banku centralnego w czynniki.STOPA_ZAGRANICZNA.
WALUTY: dict[str, str] = {
    "EUR": "euro",
    "USD": "dolar amerykański",
}

# Od kiedy pobieramy historie. 2012 daje ok. 15 lat, w tym kilka roznych rezimow rynku.
POCZATEK = date(2012, 1, 2)

# Horyzonty w dniach roboczych (sesjach NBP). Krotkie: dni i tygodnie, dlugie: miesiace.
HORYZONTY_KROTKIE = {1: "1 dzień", 5: "tydzień", 10: "2 tygodnie", 21: "miesiąc"}
HORYZONTY_DLUGIE = {63: "3 miesiące", 126: "6 miesięcy", 252: "rok"}
HORYZONTY = {**HORYZONTY_KROTKIE, **HORYZONTY_DLUGIE}
