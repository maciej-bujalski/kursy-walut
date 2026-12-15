// Service worker: najpierw siec (swieze dane), przy braku polaczenia ostatnia zapisana wersja.
// Pliki z hashem w nazwie (assets/) nie zmieniaja sie, wiec dla nich najpierw pamiec podreczna.
const PAMIEC = "kursy-v3";
const START = ["./", "index.html", "manifest.webmanifest", "ikona.svg", "ikona-192.png", "qr.svg", "dane/index.json", "dane/EUR.json", "dane/USD.json"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(PAMIEC).then((c) => c.addAll(START)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((klucze) => Promise.all(klucze.filter((k) => k !== PAMIEC).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.includes("/assets/")) {
    e.respondWith(caches.match(e.request).then((z) => z || pobierzIZapisz(e.request)));
    return;
  }
  e.respondWith(pobierzIZapisz(e.request).catch(() =>
    caches.match(e.request, { ignoreSearch: true }).then((z) => z || caches.match("index.html"))));
});

async function pobierzIZapisz(zadanie) {
  const odp = await fetch(zadanie);
  if (odp.ok) {
    const kopia = odp.clone();
    const doSprzatania = zadanie.mode === "navigate" ? odp.clone() : null; // klony przed oddaniem odpowiedzi
    caches.open(PAMIEC).then(async (c) => {
      await c.put(zadanie, kopia);
      if (doSprzatania) await sprzatnij(c, await doSprzatania.text());
    });
  }
  return odp;
}

// Po nowym wdrozeniu pliki assets/ maja nowe nazwy: usuwamy z pamieci te, do ktorych strona juz nie odsyla.
async function sprzatnij(c, html) {
  const uzywane = new Set([...html.matchAll(/assets\/[^"']+/g)].map((m) => m[0]));
  for (const z of await c.keys()) {
    const sciezka = new URL(z.url).pathname;
    const plik = sciezka.slice(sciezka.indexOf("assets/"));
    if (sciezka.includes("/assets/") && /\.(js|css)$/.test(plik) && !uzywane.has(plik)) await c.delete(z);
  }
}
