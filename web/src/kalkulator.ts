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

// marza: o ile % kurs kantoru jest gorszy od sredniego NBP; null = kurs z tabeli C
export function przelicz(kwota: number, strona: Strona, r: Rynek, marza: number | null = null): Wynik {
  if (!(kwota > 0)) return { dzis: 0, srodek: 0, od: 0, do: 0 };
  const kupno = marza == null ? r.kupno : r.sredni * (1 - marza / 100);
  const sprzedaz = marza == null ? r.sprzedaz : r.sredni * (1 + marza / 100);
  // kupujacy placi kurs sprzedazy banku, sprzedajacy dostaje kurs kupna
  const dzis = kwota * (strona === "kupno" ? sprzedaz : kupno);
  const skala = (x: number) => dzis * (x / r.sredni);
  return { dzis, srodek: skala(r.prognoza.srodek), od: skala(r.prognoza.d80), do: skala(r.prognoza.g80) };
}

export function czytajKwote(tekst: string): number {
  const x = Number(tekst.replace(/[\s ]/g, "").replace(",", "."));
  return Number.isFinite(x) && x > 0 ? x : 0;
}

export function czytajMarze(tekst: string): number | null {
  if (!tekst.trim()) return null;
  const x = Number(tekst.replace(/[\s\u00a0%]/g, "").replace(",", "."));
  return Number.isFinite(x) && x >= 0 ? x : null;
}

// data po n sesjach (dni robocze, bez swiat): do planu wymiany i terminu rozliczenia porady
export function dodajSesje(iso: string, n: number): string {
  const d = new Date(iso + "T12:00:00Z");
  while (n > 0) {
    d.setUTCDate(d.getUTCDate() + 1);
    if (d.getUTCDay() % 6 !== 0) n--;
  }
  return d.toISOString().slice(0, 10);
}
