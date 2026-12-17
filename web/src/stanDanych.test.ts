import { describe, expect, it } from "vitest";
import { opisOpoznienia, wniosekStanuDanych } from "./stanDanych";
import type { StanDanych } from "./typy";

const zrodlo = (opis: string, status: "aktualne" | "opóźnione" | "przy zmianach", opoznienie: number | null) =>
  ({ klucz: opis, opis, wydawca: "FRED", od: "2011-01-03", ostatnia: "2026-12-15", wierszy: 10, opoznienie, dozwolone: 3, status });
const kontrola = (opis: string, wynik: boolean) => ({ kontrola: opis, opis, wynik, szczegoly: wynik ? "" : "EUR: 1 dzień" });

describe("opisOpoznienia", () => {
  it("odmienia dni robocze", () => {
    expect(opisOpoznienia(0)).toBe("na bieżąco");
    expect(opisOpoznienia(1)).toBe("1 dzień roboczy");
    expect(opisOpoznienia(2)).toBe("2 dni robocze");
    expect(opisOpoznienia(5)).toBe("5 dni roboczych");
    expect(opisOpoznienia(null)).toBe("tylko przy decyzjach");
  });
});

describe("wniosekStanuDanych", () => {
  it("wszystko w porządku", () => {
    const sd: StanDanych = { zrodla: [zrodlo("A", "aktualne", 0), zrodlo("Stopa", "przy zmianach", null)],
      kontrole: [kontrola("a", true), kontrola("b", true)], ruchy: [] };
    expect(wniosekStanuDanych(sd)).toBe("Wszystkie 2 źródła są aktualne, a dane przeszły 2 z 2 kontroli jakości.");
  });
  it("wymienia opóźnione źródła i nieudane kontrole", () => {
    const sd: StanDanych = { zrodla: [zrodlo("A", "aktualne", 0), zrodlo("Ropa Brent", "opóźnione", 5)],
      kontrole: [kontrola("Tabele A i C mają te same dni", false), kontrola("b", true)], ruchy: [] };
    expect(wniosekStanuDanych(sd)).toBe(
      "Opóźnione: Ropa Brent (5 dni roboczych). Nie przeszło 1 z 2 kontroli: Tabele A i C mają te same dni.");
  });
});
