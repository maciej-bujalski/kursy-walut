// Polskie formaty liczb i dat oraz zdania opisujace sygnal. Bez jezyka porad ("kup teraz").
import type { Ocena, Strategia, WierszBacktestu } from "./typy";

const MINUS = "−";

export function liczba(x: number, miejsca = 2): string {
  const [calk, ulamek] = Math.abs(x).toFixed(miejsca).split(".");
  const grupy = calk.replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  const znak = x < 0 && Number(Math.abs(x).toFixed(miejsca)) !== 0 ? MINUS : "";
  return (znak + grupy + (ulamek ? "," + ulamek : "")).replace(/ /g, " ");
}

export function procent(x: number, miejsca = 1, zeZnakiem = false): string {
  const plus = zeZnakiem && Number(x.toFixed(miejsca)) > 0 ? "+" : "";
  return plus + liczba(x, miejsca) + "%";
}

const MIESIACE = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia",
  "września", "października", "listopada", "grudnia"];
const MIESIACE_KROTKO = ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"];

export function data(iso: string, pelna = true): string {
  const [r, m, d] = iso.split("-").map(Number);
  return pelna ? `${d} ${MIESIACE[m - 1]} ${r}` : `${d} ${MIESIACE_KROTKO[m - 1]}`;
}

export function miesiacRok(iso: string): string {
  const [r, m] = iso.split("-").map(Number);
  return `${MIESIACE_KROTKO[m - 1]} ${r}`;
}

export function opisOceny(o: Ocena): string {
  return o.replace("_", " ").replace("przecietnie", "przeciętnie");
}

const NISKO: Ocena[] = ["nisko", "raczej_nisko"];
const WYSOKO: Ocena[] = ["wysoko", "raczej_wysoko"];

export function zdanieKupujacy(o: Ocena, kod: string): string {
  if (NISKO.includes(o)) return `Kupując ${kod}, płacisz dziś korzystniej niż zwykle w ostatnich miesiącach.`;
  if (WYSOKO.includes(o)) return `Kupując ${kod}, płacisz dziś drożej niż zwykle w ostatnich miesiącach.`;
  return `Kupując ${kod}, płacisz dziś typowo jak na ostatnie miesiące.`;
}

export function zdanieSprzedajacy(o: Ocena, kod: string): string {
  if (WYSOKO.includes(o)) return `Sprzedając ${kod}, dostajesz dziś korzystniej niż zwykle w ostatnich miesiącach.`;
  if (NISKO.includes(o)) return `Sprzedając ${kod}, dostajesz dziś mniej niż zwykle w ostatnich miesiącach.`;
  return `Sprzedając ${kod}, dostajesz dziś typowo jak na ostatnie miesiące.`;
}

export function szansa(pSpadku: number): string {
  if (Math.abs(pSpadku - 50) < 5) return `${procent(pSpadku, 0)}, czyli jak rzut monetą`;
  return pSpadku > 50
    ? `${procent(pSpadku, 0)}: w podobnych okresach kurs częściej spadał`
    : `${procent(pSpadku, 0)}: w podobnych okresach kurs częściej rósł`;
}

export function wniosekBacktestu(wiersze: WierszBacktestu[], nazwy: Record<string, string>): string {
  const lepsze = wiersze.filter((w) => w.model !== "naiwny" && w.p_dm < 0.05 && w.wzgledem_naiwnego < 1);
  if (lepsze.length === 0) {
    return "Żaden model nie był istotnie lepszy od prognozy naiwnej (kurs jak dziś) w żadnym horyzoncie. " +
      "To typowy wynik dla kursów walut: dlatego prognoza pokazuje głównie zakres, w jakim kurs zwykle się porusza.";
  }
  const opis = lepsze
    .map((w) => `${nazwy[w.model] ?? w.model} (h = ${w.h} sesji, błąd ${procent((w.wzgledem_naiwnego - 1) * 100, 1, true)})`)
    .join(", ");
  return `Istotnie lepsze od prognozy naiwnej (test Diebolda-Mariano, p < 0,05): ${opis}.`;
}

export function wniosekStrategii(k: Strategia, s: Strategia): string {
  const efekt = Math.max(Math.abs(k.roznica), Math.abs(s.roznica));
  const wygrane = Math.max(k.lepiej, s.lepiej);
  if (efekt < 0.5 && wygrane < 0.5) {
    return `Średni efekt to najwyżej ${procent(efekt, 2)}, a czekanie wygrywało w mniej niż połowie okien: ` +
      "wskaźnik opisuje położenie kursu, nie przewiduje go.";
  }
  if (wygrane >= 0.5 && efekt >= 0.5) return "W tym okresie czekanie na sygnał częściej pomagało, niż szkodziło.";
  return "Efekt jest mieszany: zależy od okresu i strony wymiany.";
}

export function wniosekDniTygodnia(dni: { odchylenie: number }[], marza: number): string {
  const maks = Math.max(...dni.map((d) => Math.abs(d.odchylenie)));
  if (maks < marza / 10) {
    return `Największa różnica to ${procent(maks, 3)}, wielokrotnie mniejsze niż marża kantoru NBP (${procent(marza, 2)}): ` +
      "dzień tygodnia nie ma praktycznego znaczenia.";
  }
  return `Największa różnica to ${procent(maks, 3)} przy marży kantoru NBP ${procent(marza, 2)}.`;
}
