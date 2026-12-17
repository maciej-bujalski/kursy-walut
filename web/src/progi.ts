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


// Zmiennosc dzienna jak w zmiennosc.py: EWMA (lambda 0,94) zmieszana pol na pol ze srednia z historii do kazdego dnia.
export function zmiennoscMieszana(kurs: number[], lam = 0.94, start = 21): number[] {
  const r = kurs.slice(1).map((v, i) => Math.log(v / kurs[i]));
  const pocz = r.slice(0, start);
  const sr = pocz.reduce((a, b) => a + b, 0) / pocz.length;
  let v = pocz.reduce((a, b) => a + (b - sr) ** 2, 0) / pocz.length;
  let suma = 0;
  return kurs.map((_, i) => {
    if (i > 0) v = lam * v + (1 - lam) * r[i - 1] ** 2;
    suma += v;
    return Math.sqrt(0.5 * v + 0.5 * (suma / (i + 1)));
  });
}

// Szansa, ze kurs dojdzie do progu w ciagu h sesji, z historii: dla kazdego dnia od 2012 r. biore droge kursu
// przez kolejne h sesji i przykladam ja do dzisiejszego kursu. Kazda dzienna zmiana jest przeskalowana
// ze zmiennosci z jej dnia do dzisiejszej (spokojny rynek: drogi krotsze, nerwowy: dluzsze), bez sredniego trendu.
// Wynik to odsetek drog, ktore po drodze dotknely progu, w procentach.
export function szansaDojscia(kurs: number[], prog: number, strona: Strona, h: number): number | null {
  const teraz = kurs.at(-1)!;
  if (stanProgu(teraz, prog, strona).spelniony) return 100;
  if (kurs.length - 1 < h + 50) return null;
  const m = zmiennoscMieszana(kurs);
  const dzis = m.at(-1)!;
  const r = kurs.slice(1).map((v, i) => (Math.log(v / kurs[i]) / m[i]) * dzis);
  const mu = r.reduce((a, b) => a + b, 0) / r.length;
  const bariera = Math.log(prog / teraz);
  let trafione = 0;
  const okna = r.length - h + 1;
  for (let t = 0; t < okna; t++) {
    let s = 0;
    for (let k = 0; k < h; k++) {
      s += r[t + k] - mu;
      if (strona === "kupno" ? s <= bariera : s >= bariera) { trafione++; break; }
    }
  }
  return Math.round((trafione / okna) * 1000) / 10;
}
