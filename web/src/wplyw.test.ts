import { describe, expect, it } from "vitest";
import { histogram, scenariusz, wodospad, zdanieRozkladu, ruchCzynnika } from "./wplyw";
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
