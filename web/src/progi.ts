// Wlasne progi kursu, zapisane na urzadzeniu: "daj znac, gdy EUR spadnie ponizej 4,40 zl".

import type { Strona } from "./kalkulator";

export type Progi = Record<string, { kupno_ponizej: number | null; sprzedaz_powyzej: number | null }>;
export interface Trafienie { kod: string; strona: Strona; prog: number; kurs: number }

const liczbaLubNull = (x: unknown) => (typeof x === "number" && Number.isFinite(x) && x > 0 ? x : null);

export function czytajProgi(tekst: string | null): Progi {
  try {
    const surowe = JSON.parse(tekst ?? "{}");
    const wynik: Progi = {};
    for (const [kod, p] of Object.entries(surowe ?? {})) {
      const q = p as Record<string, unknown>;
      wynik[kod] = { kupno_ponizej: liczbaLubNull(q?.kupno_ponizej), sprzedaz_powyzej: liczbaLubNull(q?.sprzedaz_powyzej) };
    }
    return wynik;
  } catch {
    return {};
  }
}

// Kupujacy czeka, az kurs spadnie do progu; sprzedajacy, az wzrosnie do progu.
export function stanProgu(kurs: number, prog: number, strona: Strona): { spelniony: boolean; brakuje: number } {
  const spelniony = strona === "kupno" ? kurs <= prog : kurs >= prog;
  return { spelniony, brakuje: spelniony ? 0 : Math.round(((prog / kurs) - 1) * 10000) / 100 };
}

export function sprawdzProgi(progi: Progi, waluty: { kod: string; kurs: number }[]): Trafienie[] {
  const wynik: Trafienie[] = [];
  for (const { kod, kurs } of waluty) {
    const p = progi[kod];
    if (p?.kupno_ponizej && stanProgu(kurs, p.kupno_ponizej, "kupno").spelniony)
      wynik.push({ kod, strona: "kupno", prog: p.kupno_ponizej, kurs });
    if (p?.sprzedaz_powyzej && stanProgu(kurs, p.sprzedaz_powyzej, "sprzedaz").spelniony)
      wynik.push({ kod, strona: "sprzedaz", prog: p.sprzedaz_powyzej, kurs });
  }
  return wynik;
}
