import { describe, expect, it } from "vitest";
import { liczba, procent, data, opisOceny, wniosekStrategii, wniosekDniTygodnia, zdanieKupujacy, zdanieSprzedajacy, wniosekBacktestu, szansa } from "./teksty";

describe("formaty polskie", () => {
  it("przecinek dziesiętny i spacja tysięcy", () => {
    expect(liczba(4.23456, 4)).toBe("4,2346");
    expect(liczba(12345.6, 1)).toBe("12 345,6");
    expect(liczba(-1234567, 0)).toBe("−1 234 567");
  });
  it("procent ze znakiem", () => {
    expect(procent(0.84, 2, true)).toBe("+0,84%");
    expect(procent(-1.5, 1, true)).toBe("−1,5%");
    expect(procent(12, 0)).toBe("12%");
    expect(procent(0.04, 1, true)).toBe("0,0%");
    expect(procent(-0.04, 1, true)).toBe("0,0%");
  });
  it("data po polsku", () => {
    expect(data("2026-12-11")).toBe("11 grudnia 2026");
    expect(data("2026-03-02", false)).toBe("2 mar");
  });
});

describe("opis sygnału", () => {
  it("nazwy ocen bez języka porady", () => {
    expect(opisOceny("nisko")).toBe("nisko");
    expect(opisOceny("raczej_wysoko")).toBe("raczej wysoko");
  });
  it("zdania dla kupującego i sprzedającego", () => {
    expect(zdanieKupujacy("nisko", "EUR")).toContain("korzystniej niż zwykle");
    expect(zdanieKupujacy("wysoko", "EUR")).toContain("drożej niż zwykle");
    expect(zdanieSprzedajacy("wysoko", "EUR")).toContain("korzystniej niż zwykle");
    expect(zdanieKupujacy("przecietnie", "EUR")).toContain("typowo");
  });
  it("szansa spadku blisko 50% opisana jako rzut monetą", () => {
    expect(szansa(51.6)).toContain("jak rzut monetą");
    expect(szansa(62)).toContain("raczej spadek");
    expect(szansa(35)).toContain("raczej wzrost");
  });
});

describe("wniosek z backtestu", () => {
  const wiersz = (model: string, h: number, w: number, p: number) => ({
    model, h, wzgledem_naiwnego: w, p_dm: p, mae: 0, mape: 0, pokrycie80: 0.8, pokrycie95: 0.95, n: 300, trafnosc: null, p_kierunku: null,
  });
  it("uczciwie mówi, że nikt nie pobił naiwnego", () => {
    const t = wniosekBacktestu([wiersz("naiwny", 21, 1, 1), wiersz("ets", 21, 0.99, 0.4)], { ets: "ETS" });
    expect(t).toContain("Żaden model nie był istotnie lepszy");
  });
  it("wymienia modele istotnie lepsze", () => {
    const t = wniosekBacktestu([wiersz("naiwny", 21, 1, 1), wiersz("ets", 21, 0.9, 0.01)], { ets: "ETS" });
    expect(t).toContain("ETS");
    expect(t).toContain("−10,0%");
  });
});

describe("wnioski z analiz liczone z danych", () => {
  const st = (roznica: number, lepiej: number) => ({ roznica, lepiej, remis: 0.2, n: 1000 });
  it("strategia: mały efekt i mniej niż połowa wygranych", () => {
    const t = wniosekStrategii(st(-0.07, 0.47), st(0.1, 0.47));
    expect(t).toContain("mniej niż połowie okien");
    expect(t).toContain("nie przewiduje");
  });
  it("strategia: wyraźny efekt", () => {
    expect(wniosekStrategii(st(-1.2, 0.7), st(1.1, 0.65))).toContain("częściej pomagało");
  });
  it("dzień tygodnia porównany z marżą", () => {
    const dni = [{ dzien: "poniedziałek", odchylenie: -0.02, blad_sredniej: 0.01 }];
    expect(wniosekDniTygodnia(dni, 2)).toContain("mniejsze niż marża");
    expect(wniosekDniTygodnia([{ ...dni[0], odchylenie: 1.5 }], 2)).not.toContain("mniejsze niż marża");
  });
});
