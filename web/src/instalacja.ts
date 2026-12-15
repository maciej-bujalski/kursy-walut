// Instalacja na innych urzadzeniach: rozpoznanie systemu i przegladarki, zeby pokazac wlasciwa instrukcje.

export type Platforma = "ios" | "mac-safari" | "chromium" | "android" | "inne";

const KOLEJNOSC: Platforma[] = ["ios", "mac-safari", "chromium", "android"];

// iPad od iPadOS 13 przedstawia sie jak Mac, ale ma ekran dotykowy, po tym go odrozniamy.
export function platforma(ua: string, punktyDotyku: number): Platforma {
  if (/iPhone|iPad|iPod/.test(ua)) return "ios";
  if (/Macintosh/.test(ua) && punktyDotyku > 1) return "ios";
  if (/Android/.test(ua)) return "android";
  if (/Chrome\/|Edg\//.test(ua)) return "chromium";
  if (/Macintosh/.test(ua) && /Safari\//.test(ua)) return "mac-safari";
  return "inne";
}

export function kolejnosc(p: Platforma): Platforma[] {
  return p === "inne" ? [...KOLEJNOSC] : [p, ...KOLEJNOSC.filter((x) => x !== p)];
}

export const INSTRUKCJE: Record<Exclude<Platforma, "inne">, { tytul: string; tekst: string }> = {
  ios: {
    tytul: "iPhone i iPad",
    tekst: "Otwórz stronę w Safari, stuknij Udostępnij (kwadrat ze strzałką), potem „Do ekranu początkowego” i Dodaj.",
  },
  "mac-safari": {
    tytul: "Mac (Safari)",
    tekst: "W menu Plik wybierz „Dodaj do Docka”. Aplikacja otworzy się w osobnym oknie, jak każdy program.",
  },
  chromium: {
    tytul: "Windows i Mac (Chrome, Edge)",
    tekst: "Kliknij ikonę instalacji na końcu paska adresu albo w menu „Zainstaluj stronę jako aplikację”.",
  },
  android: {
    tytul: "Android",
    tekst: "W Chrome otwórz menu (trzy kropki) i wybierz „Dodaj do ekranu głównego” albo „Zainstaluj aplikację”.",
  },
};
