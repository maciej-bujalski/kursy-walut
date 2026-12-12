import { describe, expect, it } from "vitest";
import { wskazanieKupujacy, wskazanieSprzedajacy, opisCzynnika, wartoscCzynnika, kierunekCzynnika, opisReguly } from "./wskazanie";

describe("wskazanie kup/czekaj", () => {
  it("kupujący czeka, gdy model widzi spadek", () => {
    expect(wskazanieKupujacy(-0.8, 70).slowo).toBe("raczej poczekać");
    expect(wskazanieKupujacy(0.6, 35).slowo).toBe("raczej teraz");
  });
  it("sprzedający odwrotnie", () => {
    expect(wskazanieSprzedajacy(-0.8, 70).slowo).toBe("raczej teraz");
    expect(wskazanieSprzedajacy(0.6, 35).slowo).toBe("raczej poczekać");
  });
  it("brak wskazania, gdy szansa blisko 50%", () => {
    expect(wskazanieKupujacy(-0.05, 52).slowo).toBe("bez wyraźnego wskazania");
  });
});

describe("czynniki", () => {
  it("czytelne nazwy i wartości", () => {
    expect(opisCzynnika("roznica_stop")).toContain("Różnica stóp");
    expect(wartoscCzynnika("roznica_stop", 1.5)).toBe("1,50 pkt proc.");
    expect(wartoscCzynnika("ped_21", 0.0123)).toBe("+1,2%");
    expect(wartoscCzynnika("vix", Math.log(20))).toBe("20,0");
  });
  it("kierunek wpływu", () => {
    expect(kierunekCzynnika(0.3)).toContain("w górę");
    expect(kierunekCzynnika(-0.3)).toContain("w dół");
  });
});

describe("opis reguły", () => {
  it("porównuje z wymianą od razu i z zawsze czekaj", () => {
    const t = opisReguly({ roznica: -0.137, trafnosc: 0.591, czekanie: 0.307, zawsze_czekaj: 0.067, n: 1735 }, "kupno");
    expect(t).toContain("−0,14%");
    expect(t).toContain("59%");
    expect(t).toContain("taniej");
  });
});
