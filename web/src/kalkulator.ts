// Kalkulator kwoty: ile zaplacisz (albo dostaniesz) dzis i w jakim zakresie za miesiac.
// Dzis: kurs z tabeli C NBP. Za miesiac: ten sam kurs przesuniety o prognozowana zmiane kursu sredniego.

export type Strona = "kupno" | "sprzedaz";

export interface Rynek {
  kupno: number;   // bank kupuje walute od ciebie
  sprzedaz: number; // bank sprzedaje ci walute
  sredni: number;  // dzisiejszy kurs sredni (tabela A)
  prognoza: { srodek: number; d80: number; g80: number }; // kurs sredni za miesiac
}

export interface Wynik { dzis: number; srodek: number; od: number; do: number }

export function przelicz(kwota: number, strona: Strona, r: Rynek): Wynik {
  if (!(kwota > 0)) return { dzis: 0, srodek: 0, od: 0, do: 0 };
  // kupujacy placi kurs sprzedazy banku, sprzedajacy dostaje kurs kupna
  const dzis = kwota * (strona === "kupno" ? r.sprzedaz : r.kupno);
  const skala = (x: number) => dzis * (x / r.sredni);
  return { dzis, srodek: skala(r.prognoza.srodek), od: skala(r.prognoza.d80), do: skala(r.prognoza.g80) };
}

export function czytajKwote(tekst: string): number {
  const x = Number(tekst.replace(/[\s ]/g, "").replace(",", "."));
  return Number.isFinite(x) && x > 0 ? x : 0;
}
