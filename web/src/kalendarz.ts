// Kalendarz sesji NBP: tabele kursow publikowane sa w dni robocze, bez weekendow i swiat ustawowych.
import { data } from "./teksty";

const iso = (d: Date) => d.toISOString().slice(0, 10);
const dzien = (s: string) => new Date(s + "T12:00:00Z");

// Data Wielkanocy w kalendarzu gregorianskim (algorytm Meeusa/Jonesa/Butchera).
function wielkanoc(rok: number): Date {
  const a = rok % 19, b = Math.floor(rok / 100), c = rok % 100;
  const d = Math.floor(b / 4), e = b % 4, f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3);
  const h = (19 * a + b - d - g + 15) % 30, i = Math.floor(c / 4), k = c % 4;
  const l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451);
  const miesiac = Math.floor((h + l - 7 * m + 114) / 31), dzienM = ((h + l - 7 * m + 114) % 31) + 1;
  return new Date(Date.UTC(rok, miesiac - 1, dzienM, 12));
}

const pamiec = new Map<number, Set<string>>();

export function swieta(rok: number): Set<string> {
  if (pamiec.has(rok)) return pamiec.get(rok)!;
  const stale = ["01-01", "01-06", "05-01", "05-03", "08-15", "11-01", "11-11", "12-25", "12-26"];
  if (rok >= 2025) stale.push("12-24"); // Wigilia wolna od 2025 roku
  const s = new Set(stale.map((md) => `${rok}-${md}`));
  const w = wielkanoc(rok);
  const przesun = (dni: number) => iso(new Date(w.getTime() + dni * 86_400_000));
  s.add(przesun(1)); // poniedzialek wielkanocny
  s.add(przesun(60)); // Boze Cialo
  pamiec.set(rok, s);
  return s;
}

export function dzienRoboczy(s: string): boolean {
  const d = dzien(s);
  return d.getUTCDay() % 6 !== 0 && !swieta(d.getUTCFullYear()).has(s);
}

function przesunDni(s: string, o: number): string {
  const d = dzien(s);
  d.setUTCDate(d.getUTCDate() + o);
  return iso(d);
}

// Data po n sesjach NBP (n > 0).
export function dodajSesje(s: string, n: number): string {
  let d = s;
  while (n > 0) {
    d = przesunDni(d, 1);
    if (dzienRoboczy(d)) n--;
  }
  return d;
}

// Kursy z danego dnia sa w aplikacji po popoludniowej aktualizacji (zwykle po poludniu; przy opoznieniach GitHuba nawet wieczorem).
export const GODZINA_AKTUALIZACJI = 20;

// spoznienie: ile sesji NBP powinno juz byc w danych, a ich nie ma. nastepna: data kolejnych kursow.
export function swiezosc(aktualizacja: string, dzis: string, godzina: number): { spoznienie: number; nastepna: string } {
  let oczekiwana = dzis;
  if (!(dzienRoboczy(dzis) && godzina >= GODZINA_AKTUALIZACJI)) {
    do oczekiwana = przesunDni(oczekiwana, -1); while (!dzienRoboczy(oczekiwana));
  }
  let spoznienie = 0;
  for (let d = aktualizacja; d < oczekiwana; ) {
    d = dodajSesje(d, 1);
    if (d <= oczekiwana) spoznienie++;
  }
  return { spoznienie, nastepna: dodajSesje(aktualizacja, 1) };
}

const DNI = ["w niedzielę", "w poniedziałek", "we wtorek", "w środę", "w czwartek", "w piątek", "w sobotę"];

export function opisSwiezosci(aktualizacja: string, dzis: string, godzina: number): { tekst: string; ostrzezenie: boolean } {
  const { spoznienie, nastepna } = swiezosc(aktualizacja, dzis, godzina);
  const poczatek = `Dane NBP z ${data(aktualizacja)}.`;
  if (spoznienie > 0)
    return { tekst: `${poczatek} Brakuje kursów z ${spoznienie} sesji: odśwież stronę lub połącz się z internetem.`, ostrzezenie: true };
  const kiedy = nastepna === dzis ? "dziś po południu" : `${DNI[dzien(nastepna).getUTCDay()]} ${data(nastepna).replace(/ \d{4}$/, "")}`;
  return { tekst: `${poczatek} Następne ${kiedy}.`, ostrzezenie: false };
}
