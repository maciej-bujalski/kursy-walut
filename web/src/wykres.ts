// Wykres liniowy w SVG: linie, pasma niepewnosci (wachlarz prognozy), siatka i podpowiedz po najechaniu.
import { ladneZnaczniki, miejscaKroku, najblizszy, skala } from "./skale";
import { data as dataPl, miesiacRok } from "./teksty";

export interface Linia {
  nazwa: string;
  kolor: string; // zmienna CSS, np. "var(--seria)"
  x: number[]; // znaczniki czasu (ms)
  y: number[];
  przerywana?: boolean;
  etykieta?: boolean; // podpis nazwy przy koncu linii
  wypelnienie?: boolean; // pole pod linia, gradient od koloru linii do przezroczystosci
}

export interface Pasmo {
  nazwa: string;
  kolor: string;
  x: number[];
  d: number[];
  g: number[];
  krycie: number;
}

export interface Opcje {
  linie: Linia[];
  pasma?: Pasmo[];
  formatY: (v: number, miejsca: number) => string;
  znacznikDzis?: number;
  wysokosc?: number;
  opis: string; // tekst alternatywny dla czytnikow ekranu
}

const NS = "http://www.w3.org/2000/svg";
let licznikGradientow = 0;
const iso = (t: number) => new Date(t).toISOString().slice(0, 10);

function el<K extends keyof SVGElementTagNameMap>(nazwa: K, atr: Record<string, string | number>) {
  const e = document.createElementNS(NS, nazwa);
  for (const [k, v] of Object.entries(atr)) e.setAttribute(k, String(v));
  return e;
}

function znacznikiCzasu(t0: number, t1: number, szer: number): number[] {
  const dni = (t1 - t0) / 864e5;
  const maks = Math.max(2, Math.floor(szer / 90));
  const kroki = [1, 2, 3, 6, 12, 24, 36];
  const miesiace = kroki.find((k) => dni / 30.4 / k <= maks + 0.1) ?? 48; // rok to 12,0x miesiaca: bez zapasu wypadal krok 12
  const d = new Date(t0);
  d.setUTCDate(1);
  d.setUTCMonth(d.getUTCMonth() + 1);
  const wynik: number[] = [];
  while (d.getTime() <= t1) {
    if (d.getUTCMonth() % miesiace === 0 || miesiace < 12) wynik.push(d.getTime());
    d.setUTCMonth(d.getUTCMonth() + miesiace);
    if (miesiace >= 12) d.setUTCMonth(0);
  }
  return wynik;
}

export function rysuj(kontener: HTMLElement, o: Opcje): void {
  const szer = Math.max(280, kontener.clientWidth);
  const wys = o.wysokosc ?? (szer < 560 ? 240 : 320);
  const zEtykietami = o.linie.some((l) => l.etykieta); // miejsce po prawej tylko na podpisy linii
  const m = { g: 12, p: zEtykietami ? (szer < 560 ? 54 : 74) : 16, d: 28, l: 48 };
  kontener.innerHTML = "";
  kontener.style.position = "relative";

  const wszystkieX = [...o.linie.flatMap((l) => l.x), ...(o.pasma ?? []).flatMap((p) => p.x)];
  const wszystkieY = [...o.linie.flatMap((l) => l.y), ...(o.pasma ?? []).flatMap((p) => [...p.d, ...p.g])];
  const t0 = Math.min(...wszystkieX);
  const t1 = Math.max(...wszystkieX);
  const znY = ladneZnaczniki(Math.min(...wszystkieY), Math.max(...wszystkieY), wys < 300 ? 4 : 6);
  const sx = skala([t0, t1], [m.l, szer - m.p]);
  const sy = skala([znY[0], znY[znY.length - 1]], [wys - m.d, m.g]);

  const svg = el("svg", { viewBox: `0 0 ${szer} ${wys}`, width: szer, height: wys, role: "img", "aria-label": o.opis });
  const krokY = znY.length > 1 ? znY[1] - znY[0] : 1;
  const miejscaOsi = miejscaKroku(krokY);
  for (const v of znY) {
    svg.append(el("line", { x1: m.l, x2: szer - m.p, y1: sy(v), y2: sy(v), class: "siatka" }));
    const t = el("text", { x: m.l - 8, y: sy(v) + 4, class: "os", "text-anchor": "end" });
    t.textContent = o.formatY(v, miejscaOsi);
    svg.append(t);
  }
  for (const t of znacznikiCzasu(t0, t1, szer - m.l - m.p)) {
    const tekst = el("text", { x: sx(t), y: wys - 8, class: "os", "text-anchor": "middle" });
    tekst.textContent = miesiacRok(iso(t));
    svg.append(tekst);
  }

  for (const p of o.pasma ?? []) {
    const gora = p.x.map((x, i) => `${sx(x)},${sy(p.g[i])}`);
    const dol = p.x.map((x, i) => `${sx(x)},${sy(p.d[i])}`).reverse();
    svg.append(el("polygon", { points: [...gora, ...dol].join(" "), fill: p.kolor, "fill-opacity": p.krycie }));
  }
  if (o.znacznikDzis !== undefined) {
    svg.append(el("line", { x1: sx(o.znacznikDzis), x2: sx(o.znacznikDzis), y1: m.g, y2: wys - m.d, class: "dzis" }));
  }
  const etykiety: { y: number; tekst: string }[] = [];
  for (const l of o.linie) {
    const d = l.x.map((x, i) => `${i ? "L" : "M"}${sx(x).toFixed(1)},${sy(l.y[i]).toFixed(1)}`).join("");
    if (l.wypelnienie && l.x.length > 1) {
      const id = `pole-${++licznikGradientow}`;
      const grad = el("linearGradient", { id, x1: 0, y1: 0, x2: 0, y2: 1 });
      grad.append(el("stop", { offset: "0%", "stop-color": l.kolor, "stop-opacity": 0.42 }),
        el("stop", { offset: "100%", "stop-color": l.kolor, "stop-opacity": 0.03 }));
      const defs = el("defs", {});
      defs.append(grad);
      const dol = sy(znY[0]).toFixed(1);
      svg.append(defs, el("path", { d: `${d}L${sx(l.x[l.x.length - 1]).toFixed(1)},${dol}L${sx(l.x[0]).toFixed(1)},${dol}Z`,
        fill: `url(#${id})`, stroke: "none" }));
    }
    svg.append(el("path", { d, fill: "none", stroke: l.kolor, "stroke-width": 2, "stroke-linejoin": "round",
      "stroke-dasharray": l.przerywana ? "5 4" : "none" }));
    if (l.etykieta) etykiety.push({ y: sy(l.y[l.y.length - 1]), tekst: l.nazwa });
  }
  etykiety.sort((a, b) => a.y - b.y);
  for (let i = 0; i < etykiety.length; i++) {
    etykiety[i].y = Math.max(etykiety[i].y, m.g + 8, i ? etykiety[i - 1].y + 14 : 0);
  }
  for (let i = etykiety.length - 1; i >= 0; i--) {
    etykiety[i].y = Math.min(etykiety[i].y, wys - m.d - 4, i < etykiety.length - 1 ? etykiety[i + 1].y - 14 : Infinity);
  }
  for (const e of etykiety) {
    const t = el("text", { x: szer - m.p + 6, y: e.y + 4, class: "etykieta" });
    t.textContent = e.tekst;
    svg.append(t);
  }

  // warstwa podpowiedzi: pionowa linia i wartosci wszystkich serii w najblizszym dniu
  const xs = [...new Set(wszystkieX)].sort((a, b) => a - b);
  const mapy = o.linie.map((l) => new Map(l.x.map((x, i) => [x, l.y[i]])));
  const mapyPasm = (o.pasma ?? []).map((p) => new Map(p.x.map((x, i) => [x, [p.d[i], p.g[i]]])));
  const pion = el("line", { y1: m.g, y2: wys - m.d, class: "kursor", visibility: "hidden" });
  const kropki = o.linie.map((l) => el("circle", { r: 4, fill: l.kolor, class: "kropka", visibility: "hidden" }));
  svg.append(pion, ...kropki);
  const dymek = document.createElement("div");
  dymek.className = "dymek";
  dymek.hidden = true;

  const pokaz = (klientX: number) => {
    const r = svg.getBoundingClientRect();
    const x = ((klientX - r.left) / r.width) * szer;
    const i = najblizszy(xs, t0 + ((x - m.l) / (szer - m.l - m.p)) * (t1 - t0));
    const t = xs[i];
    pion.setAttribute("x1", String(sx(t)));
    pion.setAttribute("x2", String(sx(t)));
    pion.setAttribute("visibility", "visible");
    const wiersze = [`<strong>${dataPl(iso(t))}</strong>`];
    o.linie.forEach((l, k) => {
      const v = mapy[k].get(t);
      kropki[k].setAttribute("visibility", v === undefined ? "hidden" : "visible");
      if (v === undefined) return;
      kropki[k].setAttribute("cx", String(sx(t)));
      kropki[k].setAttribute("cy", String(sy(v)));
      wiersze.push(`<span class="znak" style="background:${l.kolor}"></span>${l.nazwa}: <b>${o.formatY(v, 4)}</b>`);
    });
    (o.pasma ?? []).forEach((p, k) => {
      const v = mapyPasm[k].get(t);
      if (v) wiersze.push(`${p.nazwa}: ${o.formatY(v[0], 4)} – ${o.formatY(v[1], 4)}`);
    });
    dymek.innerHTML = wiersze.join("<br>");
    dymek.hidden = false;
    const px = (sx(t) / szer) * r.width;
    dymek.style.left = `${Math.min(Math.max(px - dymek.offsetWidth / 2, 0), r.width - dymek.offsetWidth)}px`;
  };
  const ukryj = () => {
    dymek.hidden = true;
    pion.setAttribute("visibility", "hidden");
    kropki.forEach((k) => k.setAttribute("visibility", "hidden"));
  };
  svg.addEventListener("pointermove", (e) => pokaz(e.clientX));
  svg.addEventListener("pointerdown", (e) => pokaz(e.clientX));
  svg.addEventListener("pointerleave", ukryj);
  kontener.append(svg, dymek);
}
