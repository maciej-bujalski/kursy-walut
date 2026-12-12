// Service worker: najpierw siec (swieze dane), przy braku polaczenia ostatnia zapisana wersja.
// Pliki z hashem w nazwie (assets/) nie zmieniaja sie, wiec dla nich najpierw pamiec podreczna.
const PAMIEC = "kursy-v1";
const START = ["./", "index.html", "manifest.webmanifest", "ikona.svg", "dane/index.json"];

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
    caches.open(PAMIEC).then((c) => c.put(zadanie, kopia));
  }
  return odp;
}
