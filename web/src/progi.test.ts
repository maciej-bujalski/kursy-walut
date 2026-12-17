import { describe, expect, it } from "vitest";
import { czytajProgi, sprawdzProgi, progDlaSzansy, stanProgu, szansaDojscia, zmiennoscMieszana } from "./progi";

describe("własne progi kursu", () => {
  it("kurs poniżej progu kupna daje komunikat", () => {
    const k = sprawdzProgi({ EUR: { kupno_ponizej: 4.5, sprzedaz_powyzej: null } }, [{ kod: "EUR", kurs: 4.4788 }]);
    expect(k).toEqual([{ kod: "EUR", strona: "kupno", prog: 4.5, kurs: 4.4788 }]);
  });
  it("kurs powyżej progu sprzedaży daje komunikat, brak progów nic", () => {
    const waluty = [{ kod: "EUR", kurs: 4.4788 }, { kod: "USD", kurs: 4.13 }];
    expect(sprawdzProgi({ USD: { kupno_ponizej: null, sprzedaz_powyzej: 4.1 } }, waluty).map((x) => x.strona)).toEqual(["sprzedaz"]);
    expect(sprawdzProgi({}, waluty)).toEqual([]);
  });
  it("ile brakuje do progu", () => {
    expect(stanProgu(4.5, 4.41, "kupno")).toEqual({ spelniony: false, brakuje: -2 });
    expect(stanProgu(4.5, 4.59, "sprzedaz")).toEqual({ spelniony: false, brakuje: 2 });
    expect(stanProgu(4.5, 4.6, "kupno").spelniony).toBe(true);
  });
  it("uszkodzony zapis nie psuje aplikacji", () => {
    expect(czytajProgi("{zle")).toEqual({});
    expect(czytajProgi(null)).toEqual({});
    expect(czytajProgi('{"EUR":{"kupno_ponizej":"x","sprzedaz_powyzej":4.6}}')).toEqual({ EUR: { kupno_ponizej: null, sprzedaz_powyzej: 4.6 } });
  });
});

describe("szansaDojscia", () => {
  // kurs na zmiane rosnie i spada o 1% (bez trendu): w kazdym oknie 2 sesji jest ruch o 1% w obie strony
  const pila = Array.from({ length: 200 }, (_, i) => (i % 2 === 0 ? 4 : 4 * 1.01));
  it("liczy odsetek okien historii, w ktorych kurs doszedl do progu", () => {
    // okna od dolka: +1% w pierwszej sesji (trafia); od szczytu: -1%, +1% (wraca do zera, nie trafia)
    expect(szansaDojscia(pila, 4.04 * 1.005, "sprzedaz", 2)).toBe(50);
  });
  it("prog dalej niz najwiekszy ruch daje 0%", () => {
    expect(szansaDojscia(pila, 4 * 0.97, "kupno", 5)).toBe(0);
  });
  it("prog juz spelniony to 100% bez liczenia", () => {
    expect(szansaDojscia(pila, 5, "kupno", 5)).toBe(100);
  });
  it("za krotka historia daje null", () => {
    expect(szansaDojscia(pila.slice(0, 30), 4.1, "sprzedaz", 21)).toBeNull();
  });
  it("dluzszy horyzont nie zmniejsza szansy", () => {
    const losowy: number[] = [4];
    let z = 7;
    for (let i = 0; i < 1500; i++) { z = (z * 16807) % 2147483647; losowy.push(losowy[i] * Math.exp((z / 2147483647 - 0.5) * 0.01)); }
    const prog = losowy.at(-1)! * 0.99;
    const a = szansaDojscia(losowy, prog, "kupno", 5)!, b = szansaDojscia(losowy, prog, "kupno", 21)!;
    expect(b).toBeGreaterThanOrEqual(a);
    expect(a).toBeGreaterThan(0);
    expect(b).toBeLessThan(100);
  });
});

describe("zmiennoscMieszana", () => {
  it("daje te same wartosci co zmiennosc.mieszana w Pythonie", () => {
    const k = Array.from({ length: 80 }, (_, i) => 4 + 0.1 * Math.sin(i / 3) + 0.01 * (i % 7));
    const m = zmiennoscMieszana(k);
    expect(m.length).toBe(80);
    [[0, 0.00867749], [21, 0.00870767], [50, 0.00879376], [79, 0.00849885]].forEach(([i, v]) =>
      expect(m[i]).toBeCloseTo(v, 7));
  });
});

describe("progDlaSzansy", () => {
  const losowy: number[] = [4];
  let z = 11;
  for (let i = 0; i < 1500; i++) { z = (z * 16807) % 2147483647; losowy.push(losowy[i] * Math.exp((z / 2147483647 - 0.5) * 0.01)); }
  it("jest odwrotnoscia szansyDojscia", () => {
    for (const strona of ["kupno", "sprzedaz"] as const) {
      const prog = progDlaSzansy(losowy, 50, strona, 21)!;
      expect(Math.abs(szansaDojscia(losowy, prog, strona, 21)! - 50)).toBeLessThan(1);
    }
  });
  it("kupno ponizej kursu, sprzedaz powyzej, wieksza pewnosc = blizej kursu", () => {
    const teraz = losowy.at(-1)!;
    const k50 = progDlaSzansy(losowy, 50, "kupno", 21)!, k80 = progDlaSzansy(losowy, 80, "kupno", 21)!;
    expect(k50).toBeLessThan(teraz);
    expect(k80).toBeGreaterThan(k50);
    expect(progDlaSzansy(losowy, 50, "sprzedaz", 21)!).toBeGreaterThan(teraz);
  });
  it("za krotka historia daje null", () => {
    expect(progDlaSzansy(losowy.slice(0, 30), 50, "kupno", 21)).toBeNull();
  });
});
