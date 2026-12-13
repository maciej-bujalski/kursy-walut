import { describe, expect, it } from "vitest";
import { czytajKwote, czytajMarze, dodajSesje, przelicz } from "./kalkulator";

const rynek = {
  kupno: 4.0, sprzedaz: 4.1, // tabela C: bank kupuje po 4,0, sprzedaje po 4,1
  sredni: 4.05,
  prognoza: { srodek: 4.05 * 0.98, d80: 4.05 * 0.96, g80: 4.05 * 1.02 },
};

describe("przelicz", () => {
  it("kupujacy placi po kursie sprzedazy, za miesiac w zakresie 80%", () => {
    const w = przelicz(1000, "kupno", rynek);
    expect(w.dzis).toBeCloseTo(4100, 6);
    expect(w.srodek).toBeCloseTo(4100 * 0.98, 6);
    expect(w.od).toBeCloseTo(4100 * 0.96, 6);
    expect(w.do).toBeCloseTo(4100 * 1.02, 6);
  });

  it("sprzedajacy dostaje kurs kupna", () => {
    const w = przelicz(500, "sprzedaz", rynek);
    expect(w.dzis).toBeCloseTo(2000, 6);
    expect(w.od).toBeCloseTo(2000 * 0.96, 6);
    expect(w.do).toBeCloseTo(2000 * 1.02, 6);
  });

  it("zero lub ujemna kwota daje zera", () => {
    const w = przelicz(-5, "kupno", rynek);
    expect([w.dzis, w.srodek, w.od, w.do]).toEqual([0, 0, 0, 0]);
  });
});

describe("czytajKwote", () => {
  it("rozumie polski zapis", () => {
    expect(czytajKwote("1 250,50")).toBe(1250.5);
    expect(czytajKwote("1250.5")).toBe(1250.5);
    expect(czytajKwote("2 000")).toBe(2000);
  });
  it("pusty lub bledny tekst to 0", () => {
    expect(czytajKwote("")).toBe(0);
    expect(czytajKwote("abc")).toBe(0);
  });
});

describe("wlasna marza", () => {
  it("liczy od kursu sredniego w obie strony", () => {
    expect(przelicz(1000, "kupno", rynek, 0.5).dzis).toBeCloseTo(4050 * 1.005, 6);
    expect(przelicz(1000, "sprzedaz", rynek, 0.5).dzis).toBeCloseTo(4050 * 0.995, 6);
  });
  it("null oznacza tabele C", () => {
    expect(przelicz(1000, "kupno", rynek, null).dzis).toBeCloseTo(4100, 6);
  });
  it("czytajMarze: pusty tekst to null", () => {
    expect(czytajMarze("")).toBeNull();
    expect(czytajMarze("0,3")).toBe(0.3);
    expect(czytajMarze("-1")).toBeNull();
  });
});

describe("dodajSesje", () => {
  it("pomija weekendy", () => {
    expect(dodajSesje("2026-12-11", 1)).toBe("2026-12-14"); // piatek -> poniedzialek
    expect(dodajSesje("2026-12-11", 21)).toBe("2027-01-11");
  });
});
