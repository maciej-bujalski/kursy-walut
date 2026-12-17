// Ksztalt plikow JSON budowanych przez kursy.budowa (Python).

export type Ocena = "nisko" | "raczej_nisko" | "przecietnie" | "raczej_wysoko" | "wysoko";

export interface Indeks {
  aktualizacja: string;
  wygenerowano: string;
  waluty: { kod: string; nazwa: string; kurs: number; zmiana: number; ocena: Ocena; pozycja: number }[];
  horyzonty: Record<string, string>;
  modele: Record<string, string>;
  stan_danych?: StanDanych;
}

export interface ZrodloDanych {
  klucz: string; opis: string; wydawca: string; od: string; ostatnia: string; wierszy: number;
  opoznienie: number | null; dozwolone: number | null; status: "aktualne" | "opóźnione" | "przy zmianach";
}
export interface KontrolaDanych { kontrola: string; opis: string; wynik: boolean; szczegoly: string }
export interface StanDanych {
  zrodla: ZrodloDanych[];
  kontrole: KontrolaDanych[];
  ruchy: { waluta: string; data: string; zmiana: number }[];
}

export interface Okno { percentyl: number; srednia: number; min: number; max: number; odchylenie: number }

export interface Prognoza {
  h: number; etykieta: string; data: string; model: string;
  zmiana: number; srodek: number; d80: number; g80: number; d95: number; g95: number; p_spadku: number;
}

export interface WierszBacktestu {
  model: string; h: number; mae: number; mape: number; pokrycie80: number; pokrycie95: number;
  n: number; wzgledem_naiwnego: number; p_dm: number; trafnosc: number | null; p_kierunku: number | null;
}

export interface Regula { roznica: number; trafnosc: number; czekanie: number; zawsze_czekaj: number; n: number }

export interface Strategia { roznica: number; lepiej: number; remis: number; n: number }

export interface Czesci {
  srednio_jednorazowo: number; srednio_czesciami: number;
  najgorsze_jednorazowo: number; najgorsze_czesciami: number; czesci: number; co: number; n: number;
}

export interface WpisDziennika {
  data: string; strona: "kupno" | "sprzedaz"; poziom: string; haslo: string;
  kurs: number; kurs_po: number | null; zmiana: number | null; trafna: boolean | null;
}

export interface HoryzontMonitoringu {
  h: number; ocenione: number; czeka: number;
  pokrycie80: number | null; pokrycie95: number | null; mape: number | null; mape_naiwny: number | null;
  pokrycie80_mieszany?: number | null;
}
export interface Monitoring { od: string | null; horyzonty: HoryzontMonitoringu[] }

export interface WspolczynnikWplywu {
  czynnik: string; opis: string; jednostka: string; beta: number; sd: number;
  efekt_sd: number; efekt_od: number; efekt_do: number; p: number;
}
export interface Wplyw {
  regresja: { r2: number; n: number; reszta_sd: number; stala: number; od: string; do: string; wspolczynniki: WspolczynnikWplywu[] };
  rozklad: { od: string; do: string; tygodnie: number; zmiana: number; reszta: number;
    czynniki: { czynnik: string; opis: string; jednostka: string; ruch: number; wklad: number }[] };
  korelacje: { czynnik: string; opis: string; rok: number; piec_lat: number; kroczaca: { daty: string[]; wartosci: number[] } }[];
}

export interface GrupaDecyzji {
  bank: string; opis: string; kierunek: "podwyzka" | "obnizka"; n: number; od: string; ostatnia: string;
  srednia: number[]; dol: number[]; gora: number[]; reakcja: number; p_reakcja: number; po_miesiacu: number; p_po: number;
  po_bez_skrajnych: number | null; p_bez_skrajnych: number | null;
}
export interface Decyzje { przed: number; po: number; grupy: GrupaDecyzji[] }

export interface KalibracjaRezimu {
  h: number; rezim: "spokojny" | "przecietny" | "nerwowy" | "razem"; n: number;
  pokrycie_stale: number; pokrycie_skalowane: number; pokrycie_mieszane: number;
  szerokosc_stala: number; szerokosc_skalowana: number; szerokosc_mieszana: number;
}
export interface Zmiennosc {
  teraz: number; percentyl: number; rezim: "spokojny" | "przecietny" | "nerwowy"; mediana: number;
  seria: { daty: string[]; wartosci: number[] }; kalibracja: KalibracjaRezimu[];
}

export interface Waluta {
  kod: string;
  nazwa: string;
  historia: { daty: string[]; kurs: number[] };
  tabela_c: { daty: string[]; kupno: number[]; sprzedaz: number[]; marza: number; marza_srednia: number };
  sygnal: { kurs: number; data: string; okna: Record<"30" | "90" | "365", Okno>; pozycja: number; ocena: Ocena };
  prognozy: Prognoza[];
  sciezki: Record<"krotka" | "dluga", { model: string; punkty: [string, number, number, number, number, number][] }>;
  wskazanie: {
    h: number; zmiana: number; p_spadku: number;
    regula_kupno: Regula; regula_sprzedaz: Regula;
    czynniki: { cecha: string; wklad: number; wartosc: number | null }[];
  };
  porady: { strona: string; haslo: string; poziom: "teraz" | "czekaj" | "czesciami"; powody: string[] }[];
  rynek: string[];
  backtest: WierszBacktestu[];
  backtest_okres: { od: string; do: string; punkty: number; krok: number };
  analizy: {
    dni_tygodnia: { dzien: string; odchylenie: number; blad_sredniej: number }[];
    strategia_kupno: Strategia;
    strategia_sprzedaz: Strategia;
    czesci_kupno: Czesci;
    czesci_sprzedaz: Czesci;
  };
  monitoring: Monitoring;
  wplyw: Wplyw | null;
  decyzje: Decyzje | null;
  zmiennosc: Zmiennosc;
  dziennik: { wpisy: WpisDziennika[]; podsumowanie: { ocenione: number; trafne: number; czeka: number } };
}
