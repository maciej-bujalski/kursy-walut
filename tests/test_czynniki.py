from datetime import date

import httpx
import numpy as np
import pandas as pd

from kursy import czynniki

FRED_CSV = "observation_date,VIXCLS\n2026-12-09,25.1\n2026-12-10,.\n2026-12-11,26.2\n"
NBP_XML = """<?xml version="1.0" encoding="utf-8"?>
<stopy_procentowe_archiwum>
  <pozycje obowiazuje_od="2025-12-04"><pozycja id="ref" oprocentowanie="4,25" /><pozycja id="lom" oprocentowanie="4,75" /></pozycje>
  <pozycje obowiazuje_od="2026-03-05"><pozycja id="ref" oprocentowanie="4,00" /></pozycje>
</stopy_procentowe_archiwum>"""


def _klient(odpowiedz):
    return httpx.Client(transport=httpx.MockTransport(odpowiedz))


def test_fred_pomija_brakujace_wartosci():
    s = czynniki.pobierz_fred("VIXCLS", date(2026, 12, 1), _klient(lambda r: httpx.Response(200, text=FRED_CSV)))
    assert list(s.values) == [25.1, 26.2]
    assert s.index[0] == pd.Timestamp("2026-12-09")


def test_stopy_nbp_bierze_stope_referencyjna():
    s = czynniki.pobierz_stope_nbp(_klient(lambda r: httpx.Response(200, content=NBP_XML.encode())))
    assert list(s.values) == [4.25, 4.0]
    assert s.index[1] == pd.Timestamp("2026-03-05")


def test_na_dzien_uzywa_tylko_wartosci_znanych_wczesniej():
    seria = pd.Series([1.0, 2.0, 3.0], index=pd.to_datetime(["2026-01-05", "2026-01-06", "2026-01-07"]))
    daty = pd.to_datetime(["2026-01-06", "2026-01-08"])
    # opoznienie 1 dnia: 6 stycznia znamy tylko wartosc z 5 stycznia
    assert list(czynniki.na_dzien(seria, daty, opoznienie_dni=1)) == [1.0, 3.0]


def test_miesieczne_dostepne_dopiero_po_dwoch_miesiacach():
    seria = pd.Series([5.0], index=pd.to_datetime(["2026-01-01"]))  # srednia ze stycznia
    daty = pd.to_datetime(["2026-02-27", "2026-03-02"])
    wynik = czynniki.na_dzien(seria, daty, miesieczna=True)
    assert np.isnan(wynik.iloc[0]) and wynik.iloc[1] == 5.0
