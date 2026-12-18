// Przeglad kursu: statystyki wybranego okresu, miesiace i ostatnie sesje (wszystko z kursu sredniego NBP).

export interface Seria { daty: string[]; kurs: number[] }
export interface TabelaC { daty: string[]; kupno: number[]; sprzedaz: number[] }

const SESJI_W_ROKU = 252;

function odejmijMiesiace(iso: string, n: number): string {
  const [r, m, d] = iso.split("-").map(Number);
  const cel = new Date(Date.UTC(r, m - 1 - n, 1));
  const ostatniDzien = new Date(Date.UTC(cel.getUTCFullYear(), cel.getUTCMonth() + 1, 0)).getUTCDate();
  cel.setUTCDate(Math.min(d, ostatniDzien)); // 31 marca minus miesiac = 28/29 lutego
  return cel.toISOString().slice(0, 10);
}

// Okres N miesiecy wstecz; null = cala historia. Pierwsza sesja to ostatnia na granicy okresu albo przed nia,
// wiec zmiana za "miesiac" liczy sie od kursu sprzed miesiaca, a nie od pierwszej sesji po nim.
export function wytnij(h: Seria, miesiecy: number | null): Seria {
  if (miesiecy == null) return h;
  const granica = odejmijMiesiace(h.daty.at(-1)!, miesiecy);
  let i = 0;
  while (i + 1 < h.daty.length && h.daty[i + 1] <= granica) i++;
  return { daty: h.daty.slice(i), kurs: h.kurs.slice(i) };
}

export function statystyki(daty: string[], kurs: number[]) {
  const n = kurs.length;
  let iMin = 0, iMax = 0;
  kurs.forEach((v, i) => { if (v < kurs[iMin]) iMin = i; if (v > kurs[iMax]) iMax = i; });
  const zmiany = kurs.slice(1).map((v, i) => ({ proc: (v / kurs[i] - 1) * 100, log: Math.log(v / kurs[i]), data: daty[i + 1] }));
  const wzrost = zmiany.reduce((a, b) => (b.proc > a.proc ? b : a), zmiany[0] ?? { proc: 0, log: 0, data: daty[0] });
  const spadek = zmiany.reduce((a, b) => (b.proc < a.proc ? b : a), zmiany[0] ?? { proc: 0, log: 0, data: daty[0] });
  const sr = zmiany.reduce((a, b) => a + b.log, 0) / Math.max(1, zmiany.length);
  const war = zmiany.reduce((a, b) => a + (b.log - sr) ** 2, 0) / Math.max(1, zmiany.length - 1);
  const teraz = kurs[n - 1];
  return {
    od: daty[0], do: daty[n - 1], sesji: n,
    poczatek: kurs[0], koniec: teraz,
    zmiana: teraz - kurs[0], zmianaProc: (teraz / kurs[0] - 1) * 100,
    min: { kurs: kurs[iMin], data: daty[iMin] },
    max: { kurs: kurs[iMax], data: daty[iMax] },
    srednia: kurs.reduce((a, b) => a + b, 0) / n,
    drozejNizProc: (kurs.filter((v) => v < teraz).length / n) * 100,
    wzrosty: zmiany.filter((z) => z.proc > 0).length,
    spadki: zmiany.filter((z) => z.proc < 0).length,
    najwiekszyWzrost: { proc: wzrost.proc, data: wzrost.data },
    najwiekszySpadek: { proc: spadek.proc, data: spadek.data },
    zmiennoscRoczna: Math.sqrt(war * SESJI_W_ROKU) * 100,
  };
}

export interface Miesiac { miesiac: string; srednia: number; min: number; max: number; koniec: number; zmianaProc: number | null }

// Miesiace od najnowszego; zmiana = koniec miesiaca wobec konca poprzedniego.
export function miesiace(daty: string[], kurs: number[], ile: number): Miesiac[] {
  const grupy = new Map<string, number[]>();
  daty.forEach((d, i) => {
    const k = d.slice(0, 7);
    if (!grupy.has(k)) grupy.set(k, []);
    grupy.get(k)!.push(kurs[i]);
  });
  const lista = [...grupy.entries()].map(([miesiac, v]) => ({
    miesiac, srednia: v.reduce((a, b) => a + b, 0) / v.length, min: Math.min(...v), max: Math.max(...v), koniec: v.at(-1)!,
  }));
  return lista.map((m, i) => ({ ...m, zmianaProc: i > 0 ? (m.koniec / lista[i - 1].koniec - 1) * 100 : null }))
    .reverse().slice(0, ile);
}

export function ostatnieSesje(h: Seria, c: TabelaC, ile: number) {
  const pozycjaC = new Map(c.daty.map((d, i) => [d, i]));
  const wynik = [];
  for (let i = h.daty.length - 1; i >= Math.max(0, h.daty.length - ile); i--) {
    const j = pozycjaC.get(h.daty[i]);
    wynik.push({
      data: h.daty[i], kurs: h.kurs[i],
      zmianaProc: i > 0 ? (h.kurs[i] / h.kurs[i - 1] - 1) * 100 : null,
      kupno: j == null ? null : c.kupno[j], sprzedaz: j == null ? null : c.sprzedaz[j],
    });
  }
  return wynik;
}
