import { describe, expect, it } from "vitest";
import { czytajProgi, sprawdzProgi, stanProgu } from "./progi";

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
