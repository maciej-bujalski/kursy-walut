import { describe, expect, it } from "vitest";
import { dodajSesje, dzienRoboczy, opisSwiezosci, swieta, swiezosc } from "./kalendarz";

describe("święta w Polsce (dni bez tabel NBP)", () => {
  it("ruchome święta liczone od Wielkanocy", () => {
    const s = swieta(2026);
    expect(s.has("2026-04-06")).toBe(true); // poniedzialek wielkanocny, Wielkanoc 5 kwietnia
    expect(s.has("2026-06-04")).toBe(true); // Boze Cialo
    expect(swieta(2027).has("2027-03-29")).toBe(true); // Wielkanoc 2027: 28 marca
  });
  it("stałe święta, w tym Wigilia od 2025", () => {
    expect(dzienRoboczy("2026-12-24")).toBe(false);
    expect(dzienRoboczy("2026-11-11")).toBe(false);
    expect(dzienRoboczy("2026-12-23")).toBe(true);
    expect(dzienRoboczy("2026-12-12")).toBe(false); // sobota
  });
});

describe("dodajSesje", () => {
  it("pomija weekendy i święta", () => {
    expect(dodajSesje("2026-12-11", 1)).toBe("2026-12-14");
    expect(dodajSesje("2026-12-23", 1)).toBe("2026-12-28");
    expect(dodajSesje("2026-12-11", 21)).toBe("2027-01-15");
  });
});

describe("świeżość danych", () => {
  it("rano kursów z dziś jeszcze nie ma, to nie jest opóźnienie", () => {
    expect(swiezosc("2026-12-11", "2026-12-14", 10)).toEqual({ spoznienie: 0, nastepna: "2026-12-14" });
  });
  it("wieczorem brak dzisiejszych kursów to opóźnienie", () => {
    expect(swiezosc("2026-12-11", "2026-12-14", 18).spoznienie).toBe(0);
    expect(swiezosc("2026-12-11", "2026-12-14", 21).spoznienie).toBe(1);
    expect(swiezosc("2026-12-10", "2026-12-15", 10).spoznienie).toBe(2);
  });
  it("święta nie liczą się jako opóźnienie", () => {
    expect(swiezosc("2026-12-23", "2026-12-27", 20)).toEqual({ spoznienie: 0, nastepna: "2026-12-28" });
  });
});

describe("opis świeżości w nagłówku", () => {
  it("podaje termin następnych kursów", () => {
    expect(opisSwiezosci("2026-12-11", "2026-12-14", 10)).toEqual({ tekst: "Dane NBP z 11 grudnia 2026. Następne dziś po południu.", ostrzezenie: false });
    expect(opisSwiezosci("2026-12-11", "2026-12-12", 10).tekst).toBe("Dane NBP z 11 grudnia 2026. Następne w poniedziałek 14 grudnia.");
  });
  it("ostrzega, gdy brakuje sesji", () => {
    const o = opisSwiezosci("2026-12-10", "2026-12-15", 10);
    expect(o.ostrzezenie).toBe(true);
    expect(o.tekst).toBe("Dane NBP z 10 grudnia 2026. Brakuje kursów z 2 sesji: odśwież stronę lub połącz się z internetem.");
  });
});
