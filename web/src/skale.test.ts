import { describe, expect, it } from "vitest";
import { ladneZnaczniki, miejscaKroku, skala, najblizszy } from "./skale";

describe("skale wykresu", () => {
  it("ładne znaczniki obejmują zakres", () => {
    const z = ladneZnaczniki(4.213, 4.587, 5);
    expect(z[0]).toBeLessThanOrEqual(4.213);
    expect(z[z.length - 1]).toBeGreaterThanOrEqual(4.587);
    expect(z).toEqual([4.2, 4.3, 4.4, 4.5, 4.6]);
  });
  it("skala liniowa przelicza dziedzinę na piksele", () => {
    const s = skala([0, 10], [100, 200]);
    expect(s(5)).toBe(150);
  });
  it("najbliższy punkt binarnie", () => {
    expect(najblizszy([1, 3, 7, 10], 6)).toBe(2);
    expect(najblizszy([1, 3, 7, 10], -5)).toBe(0);
    expect(najblizszy([1, 3, 7, 10], 99)).toBe(3);
  });
});

describe("miejsca po przecinku osi", () => {
  it("dokładne dla kroku", () => {
    expect(miejscaKroku(0.0025)).toBe(4);
    expect(miejscaKroku(0.1)).toBe(1);
    expect(miejscaKroku(0.05)).toBe(2);
    expect(miejscaKroku(2)).toBe(0);
  });
});
