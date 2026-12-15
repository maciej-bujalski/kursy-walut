import { describe, expect, it } from "vitest";
import { platforma, kolejnosc } from "./instalacja";

const UA = {
  iphone: "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1",
  ipadNowy: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15",
  macSafari: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15",
  macChrome: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
  windowsEdge: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
  android: "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
  iphoneChrome: "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/131.0 Mobile/15E148 Safari/604.1",
};

describe("rozpoznanie urządzenia", () => {
  it("iPhone i iPad, także iPad udający Maca", () => {
    expect(platforma(UA.iphone, 5)).toBe("ios");
    expect(platforma(UA.iphoneChrome, 5)).toBe("ios");
    expect(platforma(UA.ipadNowy, 5)).toBe("ios");
  });
  it("Mac: osobno Safari i inne przeglądarki", () => {
    expect(platforma(UA.macSafari, 0)).toBe("mac-safari");
    expect(platforma(UA.macChrome, 0)).toBe("chromium");
  });
  it("Windows i Android przez Chrome lub Edge", () => {
    expect(platforma(UA.windowsEdge, 0)).toBe("chromium");
    expect(platforma(UA.android, 5)).toBe("android");
  });
  it("nieznane urządzenie", () => {
    expect(platforma("curl/8.0", 0)).toBe("inne");
  });
});

describe("kolejność instrukcji", () => {
  it("instrukcja dla tego urządzenia idzie pierwsza, reszta bez zmian", () => {
    expect(kolejnosc("android")).toEqual(["android", "ios", "mac-safari", "chromium"]);
    expect(kolejnosc("inne")).toEqual(["ios", "mac-safari", "chromium", "android"]);
  });
});
