// Wykresy SVG skladane jako tekst: rozklad kursu z roku (hero), wodospad zmiany i wplyw czynnikow.
import { histogram, type Krok } from "./wplyw";
import { liczba, procent } from "./teksty";
import type { GrupaDecyzji, KalibracjaRezimu, WspolczynnikWplywu } from "./typy";

const zl = (v: number) => liczba(v, 4);
const pp = (v: number) => procent(v, 2, true);

export function svgRozkladu(wartosci: number[], dzis: number, szerokosc = 640): string {
  const W = Math.max(300, Math.round(szerokosc)), H = W < 500 ? 170 : 210, dol = 30, gora = 26, kosze = W < 500 ? 22 : 30;
  const h = histogram(wartosci, kosze);
  const x = (v: number) => ((v - h.od) / (h.do - h.od || 1)) * W;
  const maks = Math.max(...h.liczby);
  const szer = W / kosze;
  const kDzis = Math.min(kosze - 1, Math.floor(((dzis - h.od) / (h.do - h.od || 1)) * kosze));
  const slupki = h.liczby.map((n, i) => {
    const wys = (n / maks) * (H - dol - gora);
    return `<rect x="${(i * szer + 1).toFixed(1)}" y="${(H - dol - wys).toFixed(1)}" width="${(szer - 2).toFixed(1)}" height="${wys.toFixed(1)}" rx="2" class="${i === kDzis ? "kosz-dzis" : "kosz"}"><title>${zl(h.od + i * (h.do - h.od) / kosze)}–${zl(h.od + (i + 1) * (h.do - h.od) / kosze)} zł: ${n} sesji</title></rect>`;
  }).join("");
  const xd = Math.min(W - 1, Math.max(1, x(dzis)));
  const kotwica = xd > W - 70 ? "end" : xd < 70 ? "start" : "middle";
  const posort = [...wartosci].sort((a, b) => a - b);
  const mediana = posort[Math.floor(posort.length / 2)];
  const xm = x(mediana);
  const podpisy = [`<text x="0" y="${H - 8}" class="os-tekst">${zl(h.od)}</text>`,
    `<text x="${W}" y="${H - 8}" text-anchor="end" class="os-tekst">${zl(h.do)}</text>`];
  if (xm > 90 && xm < W - 90) podpisy.push(`<text x="${xm}" y="${H - 8}" text-anchor="middle" class="os-tekst">mediana ${zl(mediana)}</text>`);
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Rozkład kursu z ostatniego roku, dziś ${zl(dzis)} zł">
    ${slupki}
    <line x1="0" x2="${W}" y1="${H - dol}" y2="${H - dol}" class="os-linia"/>
    ${xm > 0 ? `<line x1="${xm}" x2="${xm}" y1="${H - dol}" y2="${H - dol + 5}" class="os-linia"/>` : ""}
    <line x1="${xd}" x2="${xd}" y1="${gora - 6}" y2="${H - dol}" class="znacznik-dzis"/>
    <text x="${xd}" y="${gora - 12}" text-anchor="${kotwica}" class="etykieta-dzis">dziś ${zl(dzis)}</text>
    ${podpisy.join("")}
  </svg>`;
}

export function svgWodospad(kroki: Krok[], szerokosc = 560): string {
  const W = Math.max(300, Math.round(szerokosc)), wiersz = 34, lewo = Math.min(200, Math.round(W * 0.42)), prawo = 64, H = kroki.length * wiersz + 8;
  const wart = kroki.flatMap((k) => [k.start, k.koniec]).concat(0);
  const mn = Math.min(...wart), mx = Math.max(...wart);
  const x = (v: number) => lewo + ((v - mn) / (mx - mn || 1)) * (W - lewo - prawo);
  const rzedy = kroki.map((k, i) => {
    const y = i * wiersz + 6;
    const a = x(Math.min(k.start, k.koniec)), b = x(Math.max(k.start, k.koniec));
    const klasa = k.suma ? "slupek-suma" : k.nazwa === "Pozostałe czynniki" ? "slupek-reszta" : "slupek-czynnik";
    const w = k.koniec - k.start;
    const laczenie = i > 0 && !k.suma ? `<line x1="${x(k.start)}" x2="${x(k.start)}" y1="${y - wiersz + 22}" y2="${y + 4}" class="laczenie"/>` : "";
    return `${laczenie}<text x="0" y="${y + 15}" class="${k.suma ? "etykieta-mocna" : "etykieta-wiersza"}">${k.nazwa}</text>
      <rect x="${a.toFixed(1)}" y="${y + 4}" width="${Math.max(2, b - a).toFixed(1)}" height="16" rx="3" class="${klasa}"><title>${k.nazwa}: ${pp(w)}</title></rect>
      <text x="${(b + 6).toFixed(1)}" y="${y + 16}" class="${k.suma ? "wartosc-mocna" : "wartosc"}">${pp(k.suma ? k.koniec : w)}</text>`;
  }).join("");
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Rozkład zmiany kursu na czynniki">
    <line x1="${x(0)}" x2="${x(0)}" y1="0" y2="${H}" class="os-zero"/>${rzedy}</svg>`;
}

export function svgEfekty(wsp: WspolczynnikWplywu[], szerokosc = 560): string {
  const W = Math.max(300, Math.round(szerokosc)), wiersz = 44, lewo = Math.min(200, Math.round(W * 0.42)), prawo = 58, H = wsp.length * wiersz + 22;
  const zakres = Math.max(...wsp.flatMap((w) => [Math.abs(w.efekt_od), Math.abs(w.efekt_do)]), 0.1);
  const x = (v: number) => lewo + ((v + zakres) / (2 * zakres)) * (W - lewo - prawo);
  const ruch = (w: WspolczynnikWplywu) => w.jednostka === "%" ? `±${liczba(w.sd, 1)}%` : `±${liczba(w.sd, w.jednostka === "pkt proc." ? 2 : 1)} ${w.jednostka}`;
  const rzedy = wsp.map((w, i) => {
    const y = i * wiersz + 22;
    const istotny = w.p < 0.05;
    return `<text x="0" y="${y + 4}" class="etykieta-wiersza">${w.opis}<tspan x="0" dy="16" class="etykieta-pod">typowy ruch ${ruch(w)}</tspan></text>
      <line x1="${x(w.efekt_od)}" x2="${x(w.efekt_do)}" y1="${y + 8}" y2="${y + 8}" class="wasy"/>
      <circle cx="${x(w.efekt_sd)}" cy="${y + 8}" r="6" class="${istotny ? "kropka-istotna" : "kropka-nieistotna"}"><title>${w.opis}: ${pp(w.efekt_sd)} (90%: ${pp(w.efekt_od)} do ${pp(w.efekt_do)}), p = ${liczba(w.p, 3)}</title></circle>
      <text x="${W}" y="${y + 12}" text-anchor="end" class="${istotny ? "wartosc-mocna" : "wartosc"}">${pp(w.efekt_sd)}</text>`;
  }).join("");
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Wpływ czynników na kurs">
    <line x1="${x(0)}" x2="${x(0)}" y1="8" y2="${H}" class="os-zero"/>
    <text x="${x(0) - 6}" y="10" text-anchor="end" class="os-tekst">← złoty mocniejszy</text>
    <text x="${x(0) + 6}" y="10" class="os-tekst">złoty słabszy →</text>
    ${rzedy}</svg>`;
}

// Panel badania zdarzen: srednia sciezka kursu po podwyzkach i obnizkach jednego banku, z przedzialem 90%.
// Wspolna skala Y dla wszystkich paneli, zeby dalo sie je uczciwie porownac.
export const KOLOR_KIERUNKU = { podwyzka: "var(--seria)", obnizka: "var(--sprzedaz)" } as const;

export function svgDecyzji(grupy: GrupaDecyzji[], przed: number, po: number, yMin: number, yMax: number, szerokosc = 360): string {
  const W = Math.max(260, Math.round(szerokosc)), H = 230, lewo = 44, prawo = 16, gora = 14, dol = 26;
  const x = (k: number) => lewo + ((k + przed) / (przed + po)) * (W - lewo - prawo);
  const y = (v: number) => gora + ((yMax - v) / (yMax - yMin || 1)) * (H - gora - dol);
  const k = Array.from({ length: przed + po + 1 }, (_, i) => i - przed);
  const krok = (yMax - yMin) > 3 ? 1 : 0.5;
  const znaczniki: number[] = [];
  for (let v = Math.ceil(yMin / krok) * krok; v <= yMax + 1e-9; v += krok) znaczniki.push(Math.round(v * 100) / 100);
  const siatka = znaczniki.map((v) => `<line x1="${lewo}" x2="${W - prawo}" y1="${y(v)}" y2="${y(v)}" class="${v === 0 ? "os-zero" : "siatka"}"/>
    <text x="${lewo - 6}" y="${y(v) + 4}" text-anchor="end" class="os-tekst">${v > 0 ? "+" : v < 0 ? "−" : ""}${liczba(Math.abs(v), krok < 1 ? 1 : 0)}%</text>`).join("");
  const serie = grupy.map((g) => {
    const kolor = KOLOR_KIERUNKU[g.kierunek];
    const pasmo = k.map((d, i) => `${x(d).toFixed(1)},${y(g.gora[i]).toFixed(1)}`).join(" ") + " " +
      k.map((d, i) => `${x(d).toFixed(1)},${y(g.dol[i]).toFixed(1)}`).reverse().join(" ");
    const linia = k.map((d, i) => `${i ? "L" : "M"}${x(d).toFixed(1)},${y(g.srednia[i]).toFixed(1)}`).join("");
    const opis = `${g.kierunek === "podwyzka" ? "Podwyżki" : "Obniżki"} ${g.opis}, ${g.n} decyzji: w dniu decyzji ${pp(g.reakcja)}, po ${po} sesjach ${pp(g.po_miesiacu)}`;
    return `<polygon points="${pasmo}" fill="${kolor}" opacity="0.14"><title>${opis}</title></polygon>
      <path d="${linia}" fill="none" stroke="${kolor}" stroke-width="2" stroke-linejoin="round"><title>${opis}</title></path>`;
  }).join("");
  const osX = [-przed, 0, po / 2, po].map((d) => `<text x="${x(d)}" y="${H - 6}" text-anchor="middle" class="os-tekst">${d === 0 ? "decyzja" : d > 0 ? `+${d}` : d}</text>`).join("");
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Kurs przed i po decyzjach ${grupy[0]?.opis ?? ""}">
    ${siatka}<line x1="${x(0)}" x2="${x(0)}" y1="${gora}" y2="${H - dol}" class="znacznik-decyzji"/>${serie}${osX}</svg>`;
}

// Kalibracja przedzialu 80% w spokojnych, przecietnych i nerwowych okresach: trzy metody na jednej osi.
// Metody roznia sie kolorem i ksztaltem znacznika (czytelne takze bez rozrozniania kolorow).
export const METODY = [
  { klucz: "pokrycie_stale", nazwa: "stały (obecny)", klasa: "m-staly" },
  { klucz: "pokrycie_skalowane", nazwa: "skalowany zmiennością", klasa: "m-skalowany" },
  { klucz: "pokrycie_mieszane", nazwa: "mieszany", klasa: "m-mieszany" },
] as const;

const NAZWY_REZIMOW: Record<string, string> = { spokojny: "Spokojnie", przecietny: "Przeciętnie", nerwowy: "Nerwowo", razem: "Razem" };

function znacznik(klasa: string, cx: number, cy: number, tytul: string): string {
  if (klasa === "m-skalowany") return `<rect x="${cx - 5}" y="${cy - 5}" width="10" height="10" class="${klasa}"><title>${tytul}</title></rect>`;
  if (klasa === "m-mieszany") return `<path d="M${cx},${cy - 7}L${cx + 7},${cy}L${cx},${cy + 7}L${cx - 7},${cy}Z" class="${klasa}"><title>${tytul}</title></path>`;
  return `<circle cx="${cx}" cy="${cy}" r="6" class="${klasa}"><title>${tytul}</title></circle>`;
}

export function svgKalibracji(wiersze: KalibracjaRezimu[], szerokosc = 420): string {
  const W = Math.max(280, Math.round(szerokosc)), lewo = 92, prawo = 14, wiersz = 34, gora = 22;
  const H = gora + wiersze.length * wiersz + 6;
  const x = (p: number) => lewo + ((p - 50) / 50) * (W - lewo - prawo);
  const osie = [50, 60, 70, 80, 90, 100].map((p) => `<line x1="${x(p)}" x2="${x(p)}" y1="${gora - 4}" y2="${H}" class="${p === 80 ? "cel-80" : "siatka"}"/>
    <text x="${x(p)}" y="${gora - 10}" text-anchor="middle" class="os-tekst">${p}%</text>`).join("");
  const rzedy = wiersze.map((r, i) => {
    const y = gora + i * wiersz + wiersz / 2;
    const tlo = r.rezim === "razem" ? `<line x1="0" x2="${W}" y1="${y - wiersz / 2}" y2="${y - wiersz / 2}" class="os-linia"/>` : "";
    return `${tlo}<text x="0" y="${y + 4}" class="${r.rezim === "razem" ? "etykieta-mocna" : "etykieta-wiersza"}">${NAZWY_REZIMOW[r.rezim]}</text>` +
      METODY.map((m) => {
        const p = Math.max(50, Math.min(100, r[m.klucz] * 100));
        return znacznik(m.klasa, x(p), y, `${NAZWY_REZIMOW[r.rezim]}, przedział ${m.nazwa}: ${liczba(r[m.klucz] * 100, 0)}% trafień (${r.n} prognoz)`);
      }).join("");
  }).join("");
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Jak często kurs mieścił się w przedziale 80% przy różnej zmienności">${osie}${rzedy}</svg>`;
}
