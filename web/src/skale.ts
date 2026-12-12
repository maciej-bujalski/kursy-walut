// Proste skale do wykresow SVG (bez bibliotek: cala aplikacja wazy kilkadziesiat kB).

export function skala([d0, d1]: [number, number], [r0, r1]: [number, number]) {
  const k = d1 === d0 ? 0 : (r1 - r0) / (d1 - d0);
  return (x: number) => r0 + (x - d0) * k;
}

export function ladneZnaczniki(min: number, max: number, ile = 5): number[] {
  const surowy = (max - min) / Math.max(ile - 1, 1) || 1;
  const rzad = 10 ** Math.floor(Math.log10(surowy));
  const krok = [1, 2, 2.5, 5, 10].map((m) => m * rzad).find((k) => k >= surowy) ?? 10 * rzad;
  const start = Math.floor(min / krok + 1e-9) * krok;
  const wynik: number[] = [];
  for (let v = start; v <= max + krok - 1e-9; v += krok) {
    wynik.push(Number(v.toFixed(10)));
    if (v >= max - 1e-9) break;
  }
  return wynik;
}

export function najblizszy(xs: number[], x: number): number {
  let lo = 0;
  let hi = xs.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (xs[mid] < x) lo = mid;
    else hi = mid;
  }
  return Math.abs(xs[lo] - x) <= Math.abs(xs[hi] - x) ? lo : hi;
}

/** Ile miejsc po przecinku potrzeba, zeby kazdy znacznik o tym kroku byl dokladny (0,0025 -> 4). */
export function miejscaKroku(krok: number): number {
  let m = 0;
  while (m < 8 && Math.abs(krok * 10 ** m - Math.round(krok * 10 ** m)) > 1e-6) m++;
  return m;
}
