import { describe, expect, it } from "vitest";
import { miesiace, ostatnieSesje, statystyki, wytnij } from "./przeglad";

const daty = ["2026-10-30", "2026-11-02", "2026-11-03", "2026-11-30", "2026-12-01", "2026-12-02"];
const kurs = [4.0, 4.1, 4.05, 4.2, 4.0, 4.3];

describe("wytnij", () => {
  it("zaczyna od ostatniej sesji sprzed N miesiecy, zeby zmiana obejmowala caly okres", () => {
    const w = wytnij({ daty, kurs }, 1);  // 2 grudnia minus miesiac = 2 listopada
    expect(w.daty).toEqual(["2026-11-02", "2026-11-03", "2026-11-30", "2026-12-01", "2026-12-02"]);
    expect(w.kurs).toEqual([4.1, 4.05, 4.2, 4.0, 4.3]);
  });
  it("null = cala historia", () => {
    expect(wytnij({ daty, kurs }, null).daty.length).toBe(6);
  });
});

describe("statystyki", () => {
  const s = statystyki(daty, kurs);
  it("zmiana, minimum, maksimum, srednia", () => {
    expect(s.zmiana).toBeCloseTo(0.3, 10);
    expect(s.zmianaProc).toBeCloseTo(7.5, 10);
    expect(s.min).toEqual({ kurs: 4.0, data: "2026-10-30" });  // pierwsze wystapienie
    expect(s.max).toEqual({ kurs: 4.3, data: "2026-12-02" });
    expect(s.srednia).toBeCloseTo(4.108333, 5);
  });
  it("polozenie dzisiejszego kursu i dni wzrostu", () => {
    expect(s.drozejNizProc).toBeCloseTo((5 / 6) * 100, 6); // 5 z 6 sesji ponizej 4,3
    expect(s.wzrosty).toBe(3);
    expect(s.spadki).toBe(2);
  });
  it("najwiekszy dzienny wzrost i spadek z datami", () => {
    expect(s.najwiekszyWzrost.data).toBe("2026-12-02");
    expect(s.najwiekszyWzrost.proc).toBeCloseTo(7.5, 10);
    expect(s.najwiekszySpadek.data).toBe("2026-12-01");
    expect(s.najwiekszySpadek.proc).toBeCloseTo((4.0 / 4.2 - 1) * 100, 10);
  });
  it("zmiennosc roczna w procentach", () => {
    expect(s.zmiennoscRoczna).toBeGreaterThan(0);
  });
});

describe("miesiace", () => {
  it("srednia, min, max i zmiana do konca poprzedniego miesiaca, od najnowszego", () => {
    const m = miesiace(daty, kurs, 12);
    expect(m.map((x) => x.miesiac)).toEqual(["2026-12", "2026-11", "2026-10"]);
    expect(m[0]).toMatchObject({ srednia: 4.15, min: 4.0, max: 4.3, koniec: 4.3 });
    expect(m[0].zmianaProc).toBeCloseTo((4.3 / 4.2 - 1) * 100, 10);
    expect(m[2].zmianaProc).toBeNull(); // brak poprzedniego miesiaca
  });
  it("ogranicza liczbe miesiecy", () => {
    expect(miesiace(daty, kurs, 2).length).toBe(2);
  });
});

describe("ostatnieSesje", () => {
  it("od najnowszej, ze zmiana i kupnem/sprzedaza gdy sa", () => {
    const c = { daty: ["2026-12-02"], kupno: [4.2], sprzedaz: [4.4] };
    const o = ostatnieSesje({ daty, kurs }, c, 3);
    expect(o.map((x) => x.data)).toEqual(["2026-12-02", "2026-12-01", "2026-11-30"]);
    expect(o[0]).toMatchObject({ kurs: 4.3, kupno: 4.2, sprzedaz: 4.4 });
    expect(o[0].zmianaProc).toBeCloseTo(7.5, 10);
    expect(o[1].kupno).toBeNull();
  });
});
