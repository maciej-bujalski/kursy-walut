import type { StanDanych } from "./typy";

function odmiana(n: number, jeden: string, kilka: string, wiele: string): string {
  if (n === 1) return jeden;
  const j = n % 10, d = n % 100;
  return j >= 2 && j <= 4 && (d < 12 || d > 14) ? kilka : wiele;
}

export function opisOpoznienia(dni: number | null): string {
  if (dni == null) return "tylko przy decyzjach";
  if (dni === 0) return "na bieżąco";
  return `${dni} ${odmiana(dni, "dzień roboczy", "dni robocze", "dni roboczych")}`;
}

export function wniosekStanuDanych(sd: StanDanych): string {
  const opoznione = sd.zrodla.filter((z) => z.status === "opóźnione");
  const zle = sd.kontrole.filter((k) => !k.wynik);
  const n = sd.kontrole.length;
  if (!opoznione.length && !zle.length) {
    const z = sd.zrodla.length;
    return `Wszystkie ${z} ${odmiana(z, "źródło", "źródła", "źródeł")} są aktualne, a dane przeszły ${n} z ${n} kontroli jakości.`;
  }
  const czesci: string[] = [];
  if (opoznione.length) czesci.push(`Opóźnione: ${opoznione.map((z) => `${z.opis} (${opisOpoznienia(z.opoznienie)})`).join(", ")}.`);
  if (zle.length) czesci.push(`Nie przeszło ${zle.length} z ${n} kontroli: ${zle.map((k) => k.opis).join(", ")}.`);
  else czesci.push(`Dane przeszły ${n} z ${n} kontroli jakości.`);
  return czesci.join(" ");
}
