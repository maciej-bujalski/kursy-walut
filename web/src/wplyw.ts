// Sekcja "Co rusza kursem": czyste funkcje (liczby i zdania) oraz wykresy SVG skladane jako tekst.
import type { Wplyw } from "./typy";
import { data, liczba, procent } from "./teksty";

const MINUS = "−";
const Z80 = 1.2816; // kwantyl rozkladu normalnego dla przedzialu 80%

export function histogram(wartosci: number[], kosze: number): { od: number; do: number; liczby: number[] } {
  const od = Math.min(...wartosci), doo = Math.max(...wartosci);
  const szer = (doo - od) / kosze || 1;
  const liczby = new Array(kosze).fill(0);
  for (const v of wartosci) liczby[Math.min(kosze - 1, Math.floor((v - od) / szer))]++;
  return { od, do: doo, liczby };
}

export interface Krok { nazwa: string; start: number; koniec: number; suma?: boolean }

export function wodospad(r: Wplyw["rozklad"]): Krok[] {
  const kroki: Krok[] = [];
  let poziom = 0;
  const czynniki = [...r.czynniki].sort((a, b) => Math.abs(b.wklad) - Math.abs(a.wklad));
  for (const c of [...czynniki.map((c) => ({ nazwa: c.opis, w: c.wklad })), { nazwa: "Pozostałe czynniki", w: r.reszta }]) {
    kroki.push({ nazwa: c.nazwa, start: poziom, koniec: poziom + c.w });
    poziom += c.w;
  }
  kroki.push({ nazwa: "Razem", start: 0, koniec: r.zmiana, suma: true });
  return kroki;
}

export function scenariusz(wsp: { czynnik: string; beta: number }[], ruchy: Record<string, number>, resztaSd: number) {
  const srodek = wsp.reduce((s, w) => s + w.beta * (ruchy[w.czynnik] ?? 0), 0);
  return { srodek, d80: srodek - Z80 * resztaSd, g80: srodek + Z80 * resztaSd };
}

export function ruchCzynnika(v: number, jednostka: string): string {
  const miejsca = jednostka === "pkt proc." ? 2 : 1;
  const znak = v > 0 ? "+" : v < 0 ? MINUS : "";
  const liczbaBezZnaku = liczba(Math.abs(v), miejsca);
  return jednostka === "%" ? `${znak}${liczbaBezZnaku}%` : `${znak}${liczbaBezZnaku} ${jednostka}`;
}

const pkt = (v: number) => `${v > 0 ? "+" : v < 0 ? MINUS : ""}${liczba(Math.abs(v), 2)} pkt proc.`;
const NAZWY: Record<string, { nazwa: string; drozej: string; taniej: string }> = {
  EUR: { nazwa: "euro", drozej: "podrożało", taniej: "potaniało" },
  USD: { nazwa: "dolar", drozej: "podrożał", taniej: "potaniał" },
};

export function zdanieRozkladu(r: Wplyw["rozklad"], kod: string): string {
  const n = NAZWY[kod] ?? { nazwa: kod, drozej: "podrożał", taniej: "potaniał" };
  const wyjasnione = r.czynniki.reduce((s, c) => s + c.wklad, 0);
  const glowny = [...r.czynniki].sort((a, b) => Math.abs(b.wklad) - Math.abs(a.wklad))[0];
  const od = data(r.od).replace(/ \d{4}$/, "");
  let z = `Od ${od} ${n.nazwa} ${r.zmiana >= 0 ? n.drozej : n.taniej} o ${procent(Math.abs(r.zmiana), 2)}.`;
  z += ` Ruchy na rynkach światowych tłumaczą z tego ${pkt(wyjasnione)}`;
  z += glowny ? `, najwięcej: ${glowny.opis.charAt(0).toLowerCase()}${glowny.opis.slice(1)} ${ruchCzynnika(glowny.ruch, glowny.jednostka)}.` : ".";
  z += ` Pozostałe ${pkt(r.reszta)} to sprawy, których te czynniki nie obejmują, np. krajowe.`;
  return z;
}
