// Wskazanie "teraz czy za miesiac" z modelu czynnikowego i opis czynnikow po polsku.
import { liczba, procent } from "./teksty";
import type { Regula } from "./typy";

export interface Wskazanie { slowo: string; klasa: "teraz" | "czekaj" | "brak" }

const BRAK: Wskazanie = { slowo: "bez wyraźnego wskazania", klasa: "brak" };
const PROG = 5; // szansa spadku w przedziale 45-55% to praktycznie rzut moneta

export function wskazanieKupujacy(zmiana: number, pSpadku: number): Wskazanie {
  if (Math.abs(pSpadku - 50) < PROG) return BRAK;
  return zmiana < 0 ? { slowo: "raczej poczekać", klasa: "czekaj" } : { slowo: "raczej teraz", klasa: "teraz" };
}

export function wskazanieSprzedajacy(zmiana: number, pSpadku: number): Wskazanie {
  if (Math.abs(pSpadku - 50) < PROG) return BRAK;
  return zmiana > 0 ? { slowo: "raczej poczekać", klasa: "czekaj" } : { slowo: "raczej teraz", klasa: "teraz" };
}

const OPISY: Record<string, string> = {
  ped_5: "Ruch kursu w ostatnim tygodniu",
  ped_21: "Ruch kursu w ostatnim miesiącu",
  ped_63: "Ruch kursu w ostatnim kwartale",
  ped_252: "Ruch kursu w ostatnim roku",
  odchylenie_63: "Odchylenie od średniej z kwartału",
  odchylenie_252: "Odchylenie od średniej z roku",
  zmiennosc_21: "Nerwowość kursu (zmienność dzienna)",
  roznica_stop: "Różnica stóp: Polska minus zagranica",
  zmiana_roznicy_63: "Zmiana różnicy stóp w kwartale",
  vix: "Strach na rynkach (indeks VIX)",
  zmiana_vix_21: "Zmiana VIX w miesiącu",
  ropa_21: "Ropa Brent w miesiącu",
  eurusd_21: "Euro wobec dolara w miesiącu",
  obligacje_usa_21: "Rentowność obligacji USA w miesiącu",
  eurpln_21: "Kurs EUR/PLN w miesiącu",
};

export function opisCzynnika(cecha: string): string {
  return OPISY[cecha] ?? cecha;
}

export function wartoscCzynnika(cecha: string, v: number): string {
  if (cecha === "roznica_stop" || cecha === "zmiana_roznicy_63" || cecha === "obligacje_usa_21") {
    return `${liczba(v, 2)} pkt proc.`;
  }
  if (cecha === "vix") return liczba(Math.exp(v), 1);
  if (cecha === "zmiennosc_21") return procent(v * 100, 2);
  return procent(v * 100, 1, true);
}

export function kierunekCzynnika(wklad: number): string {
  return wklad > 0 ? "pcha kurs w górę" : "pcha kurs w dół";
}

export function opisReguly(r: Regula, strona: "kupno" | "sprzedaz"): string {
  const lepiej = strona === "kupno" ? r.roznica < 0 : r.roznica > 0;
  const skutek = strona === "kupno" ? (lepiej ? "taniej" : "drożej") : (lepiej ? "więcej złotych" : "mniej złotych");
  return `Średnio ${procent(r.roznica, 2, true)} (${skutek}) w porównaniu z wymianą od razu; ` +
    `decyzja trafna w ${procent(r.trafnosc * 100, 0)} przypadków, czekanie w ${procent(r.czekanie * 100, 0)}. ` +
    `Gdyby zawsze czekać miesiąc: ${procent(r.zawsze_czekaj, 2, true)}.`;
}
