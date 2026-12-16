// Sekcja "Co rusza kursem": czyste funkcje (liczby i zdania) oraz wykresy SVG skladane jako tekst.
import type { GrupaDecyzji, Wplyw, Zmiennosc } from "./typy";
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

const DOPELNIACZ: Record<string, string> = { EUR: "euro", USD: "dolara" };
const KIERUNEK = { podwyzka: "podwyżkach", obnizka: "obniżkach" } as const;

export function wniosekDecyzji(grupy: GrupaDecyzji[], kod: string): string {
  const kogo = DOPELNIACZ[kod] ?? kod;
  const kto = NAZWY[kod]?.nazwa ?? kod;
  const maks = Math.max(...grupy.map((g) => Math.abs(g.reakcja)));
  const istotne0 = grupy.filter((g) => g.p_reakcja < 0.05);
  let z = istotne0.length
    ? `W dniu decyzji kurs ${kogo} zmieniał się średnio najwyżej o ${procent(maks, 2)}; istotnie: ` +
      istotne0.map((g) => `po ${KIERUNEK[g.kierunek]} ${g.opis} (${procent(g.reakcja, 2, true)})`).join(", ") + "."
    : `W dniu decyzji kurs ${kogo} zmieniał się średnio najwyżej o ${procent(maks, 2)}, a żadna z tych reakcji nie jest istotna statystycznie. ` +
      "Rynek zwykle wycenia decyzje wcześniej, więc kurs reaguje głównie na zaskoczenia.";
  const istotnePo = grupy.filter((g) => g.p_po < 0.05);
  if (istotnePo.length)
  {
    const nijaki = kod === "EUR"; // "euro bylo drozsze", "dolar byl drozszy"
    const byl = nijaki ? "było" : "był";
    const [drozszy, tanszy] = nijaki ? ["droższe", "tańsze"] : ["droższy", "tańszy"];
    z += " Wyjątek: " + istotnePo.map((g) => `po ${KIERUNEK[g.kierunek]} ${g.opis} (${g.n} decyzji) ${kto} ${byl} po miesiącu średnio o ` +
      `${procent(Math.abs(g.po_miesiacu), 2)} ${g.po_miesiacu > 0 ? drozszy : tanszy} (p = ${liczba(g.p_po, 3)})` +
      (g.po_bez_skrajnych != null && g.p_bez_skrajnych != null && g.p_bez_skrajnych >= 0.05
        ? `, ale bez 2 najbardziej skrajnych decyzji zostaje ${procent(g.po_bez_skrajnych, 2, true)} (p = ${liczba(g.p_bez_skrajnych, 2)}), ` +
          "więc wynik ciągną pojedyncze wydarzenia" : "")).join("; ") + ".";
  }
  return z;
}

const REZIM_OPIS = { spokojny: "spokojny", przecietny: "przeciętnie nerwowy", nerwowy: "nerwowy" } as const;

export function wniosekZmiennosci(z: Zmiennosc, kod: string): string {
  const kogo = NAZWY[kod]?.nazwa === "dolar" ? "dolara" : (NAZWY[kod]?.nazwa ?? kod);
  let t = `Rynek jest teraz ${REZIM_OPIS[z.rezim]}: zmienność ${kogo} to ${procent(z.teraz, 1)} w skali roku ` +
    `(zwykle ${procent(z.mediana, 1)}), więcej niż w ${procent(z.percentyl, 0)} sesji od 2012 roku.`;
  const tydz = z.kalibracja.filter((r) => r.h === 5);
  const r = (n: string) => tydz.find((x) => x.rezim === n);
  const nerw = r("nerwowy"), spok = r("spokojny");
  if (nerw && spok) {
    t += ` Stały przedział na tydzień trafiał w nerwowych okresach w ${procent(nerw.pokrycie_stale * 100, 0)} przypadków zamiast 80%,` +
      ` a w spokojnych w ${procent(spok.pokrycie_stale * 100, 0)}.`;
    const m = tydz.filter((x) => x.rezim !== "razem").map((x) => x.pokrycie_mieszane * 100);
    const [mn, mx] = [Math.min(...m), Math.max(...m)];
    t += mx - mn <= 6
      ? ` Przedział mieszany trafiał w ${liczba(mn, 0)}–${liczba(mx, 0)}% przypadków niezależnie od warunków.`
      : ` Przedział mieszany trafiał w ${liczba(mn, 0)}–${liczba(mx, 0)}% przypadków, zależnie od warunków.`;
  }
  return t;
}
