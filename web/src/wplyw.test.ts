import { describe, expect, it } from "vitest";
import { histogram, scenariusz, wodospad, zdanieRozkladu, ruchCzynnika, wniosekDecyzji, wniosekZmiennosci } from "./wplyw";
import type { Wplyw } from "./typy";

const rozklad: Wplyw["rozklad"] = {
  od: "2026-11-17", do: "2026-12-15", tygodnie: 4, zmiana: 1.271, reszta: 0.379,
  czynniki: [
    { czynnik: "sp500", opis: "Akcje w USA (S&P 500)", jednostka: "%", ruch: -6.001, wklad: 0.832 },
    { czynnik: "obligacje", opis: "Rentowność obligacji USA", jednostka: "pkt proc.", ruch: -0.26, wklad: -0.09 },
    { czynnik: "ropa", opis: "Ropa Brent", jednostka: "%", ruch: 8.715, wklad: 0.15 },
  ],
};

describe("histogram kursów z roku", () => {
  it("dzieli zakres na równe kosze i liczy sesje", () => {
    const h = histogram([1, 2, 2, 3, 4, 4, 4, 5], 4);
    expect(h.od).toBe(1);
    expect(h.do).toBe(5);
    expect(h.liczby).toEqual([1, 2, 1, 4]); // [4, 5] domkniety z prawej: 4, 4, 4 i 5
    expect(h.liczby.reduce((a, b) => a + b)).toBe(8);
  });
  it("stały kurs nie dzieli przez zero", () => {
    expect(histogram([4, 4, 4], 5).liczby.reduce((a, b) => a + b)).toBe(3);
  });
});

describe("wodospad rozkładu zmiany", () => {
  it("kroki zaczynają się tam, gdzie skończył poprzedni, a ostatni słupek to cała zmiana", () => {
    const k = wodospad(rozklad);
    expect(k.map((x) => x.nazwa)).toEqual(["Akcje w USA (S&P 500)", "Ropa Brent", "Rentowność obligacji USA", "Pozostałe czynniki", "Razem"]);
    expect(k[0]).toMatchObject({ start: 0, koniec: 0.832 });
    expect(k[1].start).toBeCloseTo(0.832);
    expect(k[3].koniec).toBeCloseTo(1.271);
    expect(k[4]).toMatchObject({ start: 0, koniec: 1.271, suma: true });
  });
});

describe("scenariusz", () => {
  it("efekt to suma beta razy ruch, przedział 80% z odchylenia reszt", () => {
    const wsp = [{ czynnik: "vix", beta: 0.05 }, { czynnik: "eurusd", beta: -0.8 }];
    const s = scenariusz(wsp, { vix: 10, eurusd: -1 }, 0.5);
    expect(s.srodek).toBeCloseTo(1.3);
    expect(s.d80).toBeCloseTo(1.3 - 1.2816 * 0.5, 3);
    expect(s.g80).toBeCloseTo(1.3 + 1.2816 * 0.5, 3);
    expect(scenariusz(wsp, {}, 0.5).srodek).toBe(0);
  });
});

describe("opisy", () => {
  it("ruch czynnika w jego jednostkach", () => {
    expect(ruchCzynnika(-6.001, "%")).toBe("−6,0%");
    expect(ruchCzynnika(1.7, "pkt")).toBe("+1,7 pkt");
    expect(ruchCzynnika(-0.26, "pkt proc.")).toBe("−0,26 pkt proc.");
  });
  it("zdanie o ostatnich tygodniach", () => {
    expect(zdanieRozkladu(rozklad, "EUR")).toBe(
      "Od 17 listopada euro podrożało o 1,27%. Ruchy na rynkach światowych tłumaczą z tego +0,89 pkt proc., " +
      "najwięcej: akcje w USA (S&P 500) −6,0%. Pozostałe +0,38 pkt proc. to sprawy, których te czynniki nie obejmują, np. krajowe.");
  });
});

describe("decyzje o stopach", () => {
  const g = (bank: string, opis: string, kierunek: "podwyzka" | "obnizka", reakcja: number, p_reakcja: number, po_miesiacu: number, p_po: number, n = 10) =>
    ({ bank, opis, kierunek, n, od: "2012-01-01", ostatnia: "2026-01-01", srednia: [], dol: [], gora: [], reakcja, p_reakcja, po_miesiacu, p_po,
      po_bez_skrajnych: null as number | null, p_bez_skrajnych: null as number | null });
  it("bez istotnych reakcji mówi, że rynek wycenia decyzje wcześniej", () => {
    expect(wniosekDecyzji([g("NBP", "RPP (NBP)", "podwyzka", -0.102, 0.64, 0.56, 0.55), g("Fed", "Fed", "obnizka", -0.003, 0.97, 0.3, 0.6)], "EUR"))
      .toBe("W dniu decyzji kurs euro zmieniał się średnio najwyżej o 0,10%, a żadna z tych reakcji nie jest istotna statystycznie. " +
        "Rynek zwykle wycenia decyzje wcześniej, więc kurs reaguje głównie na zaskoczenia.");
  });
  it("wymienia istotne wyniki po miesiącu", () => {
    expect(wniosekDecyzji([g("NBP", "RPP (NBP)", "podwyzka", -0.13, 0.65, 2.05, 0.19), g("Fed", "Fed", "obnizka", -0.028, 0.88, 1.979, 0.045, 11)], "USD"))
      .toBe("W dniu decyzji kurs dolara zmieniał się średnio najwyżej o 0,13%, a żadna z tych reakcji nie jest istotna statystycznie. " +
        "Rynek zwykle wycenia decyzje wcześniej, więc kurs reaguje głównie na zaskoczenia. " +
        "Wyjątek: po obniżkach Fed (11 decyzji) dolar był po miesiącu średnio o 1,98% droższy (p = 0,045).");
  });
  it("rodzaj nijaki dla euro", () => {
    expect(wniosekDecyzji([g("EBC", "EBC", "obnizka", 0.02, 0.8, -0.9, 0.03, 14)], "EUR"))
      .toContain("po obniżkach EBC (14 decyzji) euro było po miesiącu średnio o 0,90% tańsze (p = 0,030).");
  });
  it("ostrzega, gdy wynik ciągną pojedyncze wydarzenia", () => {
    const fed = { ...g("Fed", "Fed", "obnizka", -0.028, 0.88, 1.979, 0.045, 11), po_bez_skrajnych: 0.9, p_bez_skrajnych: 0.161 };
    expect(wniosekDecyzji([fed], "USD")).toContain(
      "dolar był po miesiącu średnio o 1,98% droższy (p = 0,045), ale bez 2 najbardziej skrajnych decyzji zostaje +0,90% (p = 0,16), więc wynik ciągną pojedyncze wydarzenia.");
  });
});

describe("zmienność", () => {
  const k = (h: number, rezim: "spokojny" | "przecietny" | "nerwowy" | "razem", st: number, sk: number, mi: number) =>
    ({ h, rezim, n: 100, pokrycie_stale: st, pokrycie_skalowane: sk, pokrycie_mieszane: mi, szerokosc_stala: 2, szerokosc_skalowana: 2, szerokosc_mieszana: 2 });
  const z = { teraz: 4.69, percentyl: 47.7, rezim: "przecietny" as const, mediana: 4.65, seria: { daty: [], wartosci: [] },
    kalibracja: [k(5, "spokojny", 0.881, 0.802, 0.841), k(5, "przecietny", 0.827, 0.85, 0.795), k(5, "nerwowy", 0.737, 0.884, 0.8), k(5, "razem", 0.82, 0.84, 0.81)] };
  it("opisuje nerwowość rynku i kalibrację na tydzień", () => {
    expect(wniosekZmiennosci(z, "EUR")).toBe(
      "Rynek jest teraz przeciętnie nerwowy: zmienność euro to 4,7% w skali roku (zwykle 4,7%), więcej niż w 48% sesji od 2012 roku. " +
      "Stały przedział na tydzień trafiał w nerwowych okresach w 74% przypadków zamiast 80%, a w spokojnych w 88%. " +
      "Przedział mieszany trafiał w 80–84% przypadków niezależnie od warunków.");
  });
});
