import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "@fontsource-variable/bricolage-grotesque/standard.css";
import "./style.css";

import type { Indeks, Waluta, WierszBacktestu } from "./typy";
import { data, liczba, miesiacRok, wniosekDniTygodnia, wniosekStrategii, opisOceny, procent, szansa, wniosekBacktestu, wniosekMonitoringu, zdanieKupujacy, zdanieSprzedajacy } from "./teksty";
import { rysuj, type Linia, type Pasmo } from "./wykres";
import { czytajKwote, czytajMarze, przelicz, type Strona } from "./kalkulator";
import { dodajSesje, opisSwiezosci } from "./kalendarz";
import { czytajProgi, sprawdzProgi, progDlaSzansy, stanProgu, szansaDojscia, type Progi } from "./progi";
import { kierunekCzynnika, opisCzynnika, wartoscCzynnika } from "./wskazanie";
import { INSTRUKCJE, kolejnosc, platforma } from "./instalacja";
import { ruchCzynnika, scenariusz, wniosekDecyzji, wniosekZmiennosci, wodospad, zdanieRozkladu } from "./wplyw";
import { opisOpoznienia, wniosekStanuDanych } from "./stanDanych";
import { miesiace, ostatnieSesje, statystyki, wytnij } from "./przeglad";
import { svgDecyzji, svgEfekty, svgKalibracji, svgRozkladu, svgWodospad } from "./svg";

type Widok = "krotko" | "dlugo";
const stan: { indeks?: Indeks; waluta?: Waluta; widok: Widok; strona: Strona } = {
  widok: "krotko", strona: (localStorage.getItem("strona") as Strona) ?? "kupno" };
const $ = <T extends HTMLElement>(s: string) => document.querySelector(s) as T;
const czas = (iso: string) => Date.parse(iso + "T00:00:00Z");
const zl = (v: number) => liczba(v, 4);

// --- motyw: domyslnie ciemny, wybor zapamietany na urzadzeniu ---
function ustawMotyw(m: "ciemny" | "jasny") {
  document.documentElement.dataset.motyw = m;
  localStorage.setItem("motyw", m);
  $("#motyw").textContent = m === "ciemny" ? "Jasny motyw" : "Ciemny motyw";
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", m === "ciemny" ? "#0c1a20" : "#f2f5f4");
  if (stan.waluta) rysujWykresy();
}

async function pobierz<T>(plik: string): Promise<T> {
  const odp = await fetch(`dane/${plik}`);
  if (!odp.ok) throw new Error(`Nie udało się pobrać ${plik}`);
  return odp.json();
}

function listaWalut() {
  const i = stan.indeks!;
  $("#waluty").innerHTML = i.waluty.map((w) => `
    <button class="waluta" data-kod="${w.kod}" aria-pressed="${w.kod === stan.waluta?.kod}">
      <span class="kod">${w.kod}</span>
      <span class="kurs">${zl(w.kurs)}</span>
      <span class="zmiana">${procent(w.zmiana, 2, true)}</span>
    </button>`).join("");
}

function okno(dni: "30" | "90" | "365", opis: string) {
  const o = stan.waluta!.sygnal.okna[dni];
  const ponizej = 100 - o.percentyl;
  return `<tr><th scope="row">${opis}</th>
    <td>${procent(ponizej, 0)} sesji z wyższym kursem</td>
    <td>${procent(o.odchylenie, 2, true)} od średniej ${zl(o.srednia)}</td>
    <td class="zakres">${zl(o.min)} – ${zl(o.max)}</td></tr>`;
}

const NAZWA_KROTKA: Record<string, string> = { EUR: "euro", USD: "dolara" };

function hero() {
  const w = stan.waluta!;
  const s = w.sygnal;
  const zmiana = stan.indeks!.waluty.find((x) => x.kod === w.kod)?.zmiana ?? 0;
  $("#t-hero").textContent = `1 ${w.kod === "EUR" ? "euro" : w.nazwa} kosztuje`;
  $("#hero-liczba").innerHTML = `${zl(s.kurs)}<span> zł</span>`;
  $("#hero-meta").textContent = `Kurs średni NBP z ${data(s.data)}, ${procent(zmiana, 2, true)} od poprzedniej sesji.`;
  const pct = s.okna["365"].percentyl;
  $("#hero-werdykt").textContent = pct >= 50
    ? `Drożej niż w ${procent(pct, 0)} sesji z ostatniego roku`
    : `Taniej niż w ${procent(100 - pct, 0)} sesji z ostatniego roku`;
  const rok = w.historia.kurs.slice(-252);
  $("#rozklad-roku").innerHTML = svgRozkladu(rok, s.kurs, $("#rozklad-roku").clientWidth || 640);
  $("#rozklad-podpis").textContent = `Ile sesji z ostatniego roku (${rok.length}) miało kurs w danym przedziale. Kreska: dzisiejszy kurs.`;
  const kogo = NAZWA_KROTKA[w.kod] ?? w.kod;
  $("#porady").innerHTML = w.porady.map((p) => `
    <div class="werdykt ${p.strona} ${p.poziom}">
      <p class="werdykt-kto">${p.strona === "kupno" ? `Kupujesz ${kogo}` : `Sprzedajesz ${kogo}`}</p>
      <p class="werdykt-haslo">${p.haslo}</p>
      <ul class="powody">${p.powody.map((z) => `<li>${z}</li>`).join("")}</ul>
    </div>`).join("");
}

function sygnal() {
  const w = stan.waluta!;
  const s = w.sygnal;
  const p21 = w.prognozy.find((p) => p.h === 21)!;
  $("#sygnal").innerHTML = `
    <h3 class="podtytul">Gdzie jest kurs na tle ostatnich miesięcy</h3>
    <div class="skala" role="img" aria-label="Położenie kursu: ${liczba(s.pozycja, 0)} na 100">
      <div class="tor">${[20, 40, 60, 80].map((p) => `<i style="left:${p}%"></i>`).join("")}
        <b style="left:${s.pozycja}%"></b></div>
      <div class="podpisy"><span>najniżej</span><span>${opisOceny(s.ocena)}: ${liczba(s.pozycja, 0)}/100</span><span>najwyżej</span></div>
    </div>
    <ul class="zdania">
      <li>${zdanieKupujacy(s.ocena, w.kod)}</li>
      <li>${zdanieSprzedajacy(s.ocena, w.kod)}</li>
      <li>Szansa, że za miesiąc kurs będzie niższy niż dziś: ${szansa(p21.p_spadku)}.</li>
    </ul>
    <details class="dlaczego"><summary>Jak liczone jest położenie</summary>
      <p>Położenie ${liczba(s.pozycja, 0)}/100 to średnia ważona percentyli z trzech okresów (90 dni liczy się podwójnie).
      Percentyl mówi, w ilu sesjach z okresu kurs był niższy niż dziś.</p>
      <div class="przewijana"><table>
        <thead><tr><th>Okres</th><th>Położenie</th><th>Odchylenie</th><th>Min – max</th></tr></thead>
        <tbody>${okno("30", "30 dni")}${okno("90", "90 dni")}${okno("365", "rok")}</tbody>
      </table></div>
    </details>
    <p class="kantor">Kurs w kantorze NBP (tabela C): kupno ${zl(w.tabela_c.kupno.at(-1)!)} zł,
      sprzedaż ${zl(w.tabela_c.sprzedaz.at(-1)!)} zł. Różnica ${procent(w.tabela_c.marza, 2)} kursu
      (średnio w roku ${procent(w.tabela_c.marza_srednia, 2)}). W banku lub kantorze marża bywa inna.</p>`;
}

function wskazanie() {
  const w = stan.waluta!;
  const ws = w.wskazanie;
  const p21 = w.prognozy.find((p) => p.h === ws.h)!;
  const kier = w.backtest.find((r) => r.model === "ridge" && r.h === ws.h);
  const istotny = kier?.p_kierunku != null && kier.p_kierunku < 0.05;
  const czynniki = ws.czynniki.slice(0, 6);
  const maks = Math.max(...czynniki.map((c) => Math.abs(c.wklad)), 0.01);
  $("#wskazanie").innerHTML = `
    <h3 class="podtytul">Co mówi rynek</h3>
    <ul class="powody">${w.rynek.map((z) => `<li>${z}</li>`).join("")}</ul>
    <p class="male">Model za miesiąc: ok. ${zl(p21.srodek)} zł (${procent(ws.zmiana, 2, true)}).
      ${kier?.trafnosc != null ? `Kierunek na miesiąc trafiał w ${procent(kier.trafnosc * 100, 0)} przypadków` +
        (istotny ? ", istotnie lepiej niż rzut monetą." : ", co nie jest pewną przewagą: porada to przesłanka, nie gwarancja.") : ""}</p>
    <h3 class="podtytul">Co dziś najmocniej wpływa na prognozę</h3>
    <div class="czynniki">${czynniki.map((c) => `
      <div class="czynnik">
        <span class="nazwa">${opisCzynnika(c.cecha)}<small>${c.wartosc == null ? "brak danych" : wartoscCzynnika(c.cecha, c.wartosc)}</small></span>
        <span class="tor0"><b style="${c.wklad < 0 ? "right:50%" : "left:50%"};width:${(Math.abs(c.wklad) / maks) * 50}%"></b></span>
        <span class="liczba">${procent(c.wklad, 2, true)}<small>${kierunekCzynnika(c.wklad)}</small></span>
      </div>`).join("")}
    </div>
    <p class="male">Wkład = o ile dany czynnik przesuwa prognozę na miesiąc względem przeciętnej sytuacji.
      Kurs w górę oznacza słabszego złotego (waluta droższa).</p>`;
}

function kalkulator() {
  const w = stan.waluta!;
  const kwota = czytajKwote($<HTMLInputElement>("#kwota").value);
  const marza = czytajMarze($<HTMLInputElement>("#marza").value);
  const p = w.prognozy.find((x) => x.h === 21)!;
  const c = w.tabela_c;
  const r = przelicz(kwota, stan.strona, {
    kupno: c.kupno.at(-1)!, sprzedaz: c.sprzedaz.at(-1)!, sredni: w.sygnal.kurs, prognoza: p }, marza);
  const kupuje = stan.strona === "kupno";
  const zl2 = (v: number) => `${liczba(v, 2)} zł`;
  $("#kwota-kod").textContent = w.kod;
  document.querySelectorAll("[data-strona]").forEach((b) =>
    b.setAttribute("aria-pressed", String((b as HTMLElement).dataset.strona === stan.strona)));
  if (kwota === 0) {
    $("#kalkulator-wynik").innerHTML = '<p class="male">Wpisz kwotę w walucie, np. 1 000.</p>';
    $("#plan-czesci").innerHTML = "";
    return;
  }
  const kursTeraz = r.dzis / kwota;
  const zrodlo = marza == null ? `${kupuje ? "sprzedaż" : "kupno"}, tabela C NBP` : `średni NBP ${kupuje ? "+" : "−"} ${liczba(marza, 2)}%`;
  const roznica = (v: number) => procent((v / r.dzis - 1) * 100, 1, true);
  $("#kalkulator-wynik").innerHTML = `
    <dl class="liczby">
      <div><dt>${kupuje ? "Zapłacisz dziś" : "Dostaniesz dziś"}</dt><dd>${zl2(r.dzis)}</dd>
        <dd class="male">po kursie ${zl(kursTeraz)} zł (${zrodlo})</dd></div>
      <div><dt>Za miesiąc, 80% szans w zakresie</dt><dd>${zl2(r.od)} – ${zl2(r.do)}</dd>
        <dd class="male">od ${roznica(r.od)} do ${roznica(r.do)}; model: ok. ${zl2(r.srodek)}</dd></div>
    </dl>
    <p class="male">${kupuje
      ? `W najgorszym typowym scenariuszu czekanie kosztuje ${zl2(Math.max(r.do - r.dzis, 0))} więcej, w najlepszym oszczędzasz ${zl2(Math.max(r.dzis - r.od, 0))}.`
      : `W najgorszym typowym scenariuszu po miesiącu dostajesz ${zl2(Math.max(r.dzis - r.od, 0))} mniej, w najlepszym ${zl2(Math.max(r.do - r.dzis, 0))} więcej.`}
      ${marza == null ? "Kantor lub bank może mieć inną marżę niż tabela C NBP: wpisz swoją wyżej." : ""}</p>`;
  planCzesci(kwota, kursTeraz);
}

function planCzesci(kwota: number, kursTeraz: number) {
  const w = stan.waluta!;
  const kupuje = stan.strona === "kupno";
  const cz = kupuje ? w.analizy.czesci_kupno : w.analizy.czesci_sprzedaz;
  const za = (dni: number) => { const d = new Date(); d.setDate(d.getDate() + dni);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
  const terminy = Array.from({ length: cz.czesci }, (_, i) => (i === 0 ? "dziś" : data(za(7 * i), false)));
  const czesc = kwota / cz.czesci;
  const wartosc = kwota * kursTeraz;
  const zl2 = (v: number) => `${liczba(v, 2)} zł`;
  $("#plan-czesci").innerHTML = `
    <ol class="plan">${terminy.map((t) => `<li><span>${t}</span><b class="liczba">${liczba(czesc, 2)} ${w.kod}</b></li>`).join("")}</ol>
    <p class="male">Od 2020 r. (${liczba(cz.n, 0)} przypadków) ${kupuje ? "kupno" : "sprzedaż"} całej kwoty jednego dnia w 5% najgorszych przypadków
      wychodziło o ${procent(cz.najgorsze_jednorazowo, 2)} ${kupuje ? "drożej" : "gorzej"} od średniego kursu z tych ${cz.co * (cz.czesci - 1) + 1} sesji
      (dla tej kwoty ok. ${zl2(wartosc * cz.najgorsze_jednorazowo / 100)}), a w ${cz.czesci} częściach co tydzień o ${procent(cz.najgorsze_czesciami, 2)}
      (ok. ${zl2(wartosc * cz.najgorsze_czesciami / 100)}). Średnio obie metody wychodzą tak samo: części nie dają lepszego kursu,
      tylko chronią przed trafieniem w zły dzień.</p>`;
}

function dziennikPorad() {
  const dz = stan.waluta!.dziennik;
  const p = dz.podsumowanie;
  const pierwszy = dz.wpisy.at(-1)?.data;
  $("#dziennik-wniosek").textContent = p.ocenione > 0
    ? `Trafne porady: ${p.trafne} z ${p.ocenione} (${procent((p.trafne / p.ocenione) * 100, 0)}). Czeka na rozliczenie: ${p.czeka}.`
    : pierwszy
      ? `Dziennik prowadzony od ${data(pierwszy)}. Pierwsze rozliczenie po 21 sesjach, ok. ${data(dodajSesje(pierwszy, 21))}.`
      : "Dziennik jest jeszcze pusty.";
  const wynik = (t: boolean | null, kursPo: number | null, poziom: string) =>
    kursPo == null ? '<span class="przygaszony">czeka</span>' : poziom === "czesciami" ? '<span class="przygaszony">bez oceny</span>'
      : t === null ? "bez zmiany" : t ? "<b>trafna</b>" : "nietrafna";
  $("#dziennik").innerHTML = `<thead><tr><th>Dzień</th><th>Strona</th><th>Porada</th><th>Kurs wtedy</th><th>Po miesiącu</th><th>Wynik</th></tr></thead>
    <tbody>${dz.wpisy.slice(0, 20).map((x) => `<tr><td>${data(x.data, false)}</td><td>${x.strona === "kupno" ? "kupno" : "sprzedaż"}</td>
      <td>${x.haslo}</td><td class="liczba">${zl(x.kurs)}</td>
      <td class="liczba">${x.kurs_po == null ? "" : `${zl(x.kurs_po)} (${procent(x.zmiana!, 2, true)})`}</td>
      <td>${wynik(x.trafna, x.kurs_po, x.poziom)}</td></tr>`).join("")}</tbody>`;
}

function monitoringPrognoz() {
  const w = stan.waluta!;
  const m = w.monitoring;
  const etykiety = Object.fromEntries(Object.entries(stan.indeks!.horyzonty).map(([h, e]) => [Number(h), e]));
  const model = w.prognozy[0]?.model;
  const bt = (h: number) => w.backtest.find((r) => r.model === model && r.h === h);
  const bt80 = Object.fromEntries(m.horyzonty.map((x) => [x.h, bt(x.h)?.pokrycie80]).filter(([, v]) => v != null));
  $("#monitoring-wniosek").textContent = wniosekMonitoringu(m, bt80 as Record<number, number>, etykiety);
  const para = (zywo: number | null, wstecz: number | undefined, miejsca: number) =>
    `${zywo == null ? "–" : procent(zywo, miejsca)} <span class="przygaszony">/ ${wstecz == null ? "–" : procent(wstecz, miejsca)}</span>`;
  $("#monitoring").innerHTML = `<thead><tr><th>Horyzont</th><th>Rozliczone</th><th>Czeka</th>
      <th>W przedziale 80%<br><span class="przygaszony">na żywo / backtest</span></th>
      <th>W przedziale 95%<br><span class="przygaszony">na żywo / backtest</span></th>
      <th>Mieszany 80%<br><span class="przygaszony">na żywo</span></th>
      <th>Średni błąd<br><span class="przygaszony">model / naiwny</span></th></tr></thead>
    <tbody>${m.horyzonty.map((x) => {
      const b = bt(x.h);
      return `<tr><td>${etykiety[x.h] ?? x.h}</td><td class="liczba">${x.ocenione}</td><td class="liczba">${x.czeka}</td>
        <td class="liczba">${para(x.pokrycie80, b ? b.pokrycie80 * 100 : undefined, 0)}</td>
        <td class="liczba">${para(x.pokrycie95, b ? b.pokrycie95 * 100 : undefined, 0)}</td>
        <td class="liczba">${x.pokrycie80_mieszany == null ? "–" : procent(x.pokrycie80_mieszany, 0)}</td>
        <td class="liczba">${x.mape == null ? "–" : `${procent(x.mape, 2)} <span class="przygaszony">/ ${procent(x.mape_naiwny!, 2)}</span>`}</td></tr>`;
    }).join("")}</tbody>`;
}

function rysujWykresy() {
  const w = stan.waluta!;
  const sciezka = w.sciezki[stan.widok === "krotko" ? "krotka" : "dluga"];
  const ileWstecz = stan.widok === "krotko" ? 126 : 756;
  const h = w.historia;
  const od = h.daty.length - ileWstecz;
  const ostatni = czas(h.daty.at(-1)!);
  const xp = [ostatni, ...sciezka.punkty.map((p) => czas(p[0]))];
  const kurs = h.kurs.at(-1)!;
  const pasma: Pasmo[] = [
    { nazwa: "Przedział 95%", kolor: "var(--seria)", krycie: 0.12, x: xp,
      d: [kurs, ...sciezka.punkty.map((p) => p[4])], g: [kurs, ...sciezka.punkty.map((p) => p[5])] },
    { nazwa: "Przedział 80%", kolor: "var(--seria)", krycie: 0.2, x: xp,
      d: [kurs, ...sciezka.punkty.map((p) => p[2])], g: [kurs, ...sciezka.punkty.map((p) => p[3])] },
  ];
  const linie: Linia[] = [
    { nazwa: "Kurs średni", kolor: "var(--seria)", x: h.daty.slice(od).map(czas), y: h.kurs.slice(od) },
    { nazwa: "Prognoza", kolor: "var(--tekst)", przerywana: true, x: xp, y: [kurs, ...sciezka.punkty.map((p) => p[1])] },
  ];
  rysuj($("#wykres"), { linie, pasma, formatY: (v, miejsca) => liczba(v, miejsca), znacznikDzis: ostatni,
    opis: `Kurs ${w.kod} i prognoza z przedziałami niepewności` });
  $("#model-sciezki").textContent = stan.indeks!.modele[sciezka.model];

  const c = w.tabela_c;
  rysuj($("#wykres-c"), {
    linie: [
      { nazwa: "Sprzedaż", kolor: "var(--sprzedaz)", x: c.daty.map(czas), y: c.sprzedaz, etykieta: true },
      { nazwa: "Kupno", kolor: "var(--kupno)", x: c.daty.map(czas), y: c.kupno, etykieta: true },
    ],
    formatY: (v, miejsca) => liczba(v, miejsca), wysokosc: 220, opis: `Kupno i sprzedaż ${w.kod} w tabeli C NBP z ostatniego roku`,
  });
}

// Przeglad kursu: wybrany okres na wykresie, liczby okresu, ostatnie sesje i miesiace.
let zakresPrzegladu: number | null = Number(localStorage.getItem("zakres") ?? 3) || null;
const NAZWY_ZAKRESU: Record<string, string> = { "1": "W ostatnim miesiącu", "3": "W ostatnich 3 miesiącach",
  "6": "W ostatnim półroczu", "12": "W ostatnim roku", "60": "W ostatnich 5 latach", "": "Od 2012 roku" };

function przegladKursu() {
  const w = stan.waluta!;
  document.querySelectorAll<HTMLButtonElement>("[data-zakres]").forEach((b) =>
    b.setAttribute("aria-pressed", String(b.dataset.zakres === String(zakresPrzegladu ?? ""))));
  const o = wytnij(w.historia, zakresPrzegladu);
  const s = statystyki(o.daty, o.kurs);
  const okres = NAZWY_ZAKRESU[String(zakresPrzegladu ?? "")];
  // euro: rodzaj nijaki (zdrozalo), dolar: meski (zdrozal)
  const [podmiot, koncowka] = w.kod === "EUR" ? ["euro", "o"] : w.kod === "USD" ? ["dolar", ""] : [`kurs ${w.kod}`, ""];
  $("#przeglad-wniosek").textContent = Math.abs(s.zmianaProc) < 0.005
    ? `${okres} kurs ${w.kod} się nie zmienił.`
    : `${okres} ${podmiot} ${s.zmiana > 0 ? "zdrożał" : "staniał"}${koncowka} o ${procent(Math.abs(s.zmianaProc), 2)}: z ${zl(s.poczatek)} do ${zl(s.koniec)} zł.`;
  const pole = (etykieta: string, wartosc: string, dopisek = "") =>
    `<div><dt>${etykieta}</dt><dd>${wartosc}${dopisek ? `<small>${dopisek}</small>` : ""}</dd></div>`;
  $("#przeglad-liczby").innerHTML = [
    pole("Zmiana", `${s.zmiana > 0 ? "+" : ""}${zl(s.zmiana)} zł`, procent(s.zmianaProc, 2, true)),
    pole("Najniżej", `${zl(s.min.kurs)} zł`, data(s.min.data)),
    pole("Najwyżej", `${zl(s.max.kurs)} zł`, data(s.max.data)),
    pole("Średnio", `${zl(s.srednia)} zł`, `${liczba(s.sesji, 0)} sesji`),
    pole("Dziś drożej niż", procent(s.drozejNizProc, 0), "sesji z okresu"),
    pole("Dni wzrostu / spadku", `${s.wzrosty} / ${s.spadki}`),
    pole("Największy wzrost", procent(s.najwiekszyWzrost.proc, 2, true), data(s.najwiekszyWzrost.data)),
    pole("Największy spadek", procent(s.najwiekszySpadek.proc, 2, true), data(s.najwiekszySpadek.data)),
    pole("Zmienność", procent(s.zmiennoscRoczna, 1), "w skali roku"),
  ].join("");
  const sesje = ostatnieSesje(w.historia, w.tabela_c, 10);
  const pr = (v: number | null) => (v == null ? "–" : procent(v, 2, true));
  $("#ostatnie-sesje").innerHTML = `<thead><tr><th>Dzień</th><th>Średni</th><th>Zmiana</th><th>Kupno</th><th>Sprzedaż</th></tr></thead>
    <tbody>${sesje.map((x) => `<tr><td>${data(x.data, false)}</td><td class="liczba">${zl(x.kurs)}</td>
      <td class="liczba">${pr(x.zmianaProc)}</td><td class="liczba">${x.kupno == null ? "–" : zl(x.kupno)}</td>
      <td class="liczba">${x.sprzedaz == null ? "–" : zl(x.sprzedaz)}</td></tr>`).join("")}</tbody>`;
  $("#miesiace").innerHTML = `<thead><tr><th>Miesiąc</th><th>Średnio</th><th>Od – do</th><th>Zmiana</th></tr></thead>
    <tbody>${miesiace(w.historia.daty, w.historia.kurs, 12).map((m) => `<tr><td>${miesiacRok(m.miesiac + "-01")}</td>
      <td class="liczba">${zl(m.srednia)}</td><td class="liczba">${zl(m.min)} – ${zl(m.max)}</td>
      <td class="liczba">${pr(m.zmianaProc)}</td></tr>`).join("")}</tbody>`;
  rysujPrzeglad();
}

function rysujPrzeglad() {
  const w = stan.waluta!;
  const o = wytnij(w.historia, zakresPrzegladu);
  const linie: Linia[] = [{ nazwa: "Kurs średni", kolor: "var(--seria)", x: o.daty.map(czas), y: o.kurs }];
  // kupno i sprzedaz z tabeli C sa w danych za ostatni rok: pokazuje je, gdy okres sie w nim miesci
  const c = w.tabela_c;
  const zC = zakresPrzegladu != null && zakresPrzegladu <= 12 && c.daty.length > 0;
  if (zC) {
    const i = c.daty.findIndex((d) => d >= o.daty[0]);
    const od = i < 0 ? c.daty.length : i;
    linie.push({ nazwa: "Sprzedaż", kolor: "var(--sprzedaz)", x: c.daty.slice(od).map(czas), y: c.sprzedaz.slice(od) },
      { nazwa: "Kupno", kolor: "var(--kupno)", x: c.daty.slice(od).map(czas), y: c.kupno.slice(od) });
  }
  $("#przeglad-legenda").innerHTML = `<span><i class="l-seria"></i>kurs średni NBP</span>` +
    (zC ? `<span><i class="l-sprzedaz"></i>sprzedaż (tabela C)</span><span><i class="l-kupno"></i>kupno (tabela C)</span>` : "");
  rysuj($("#wykres-przegladu"), { linie, formatY: (v, miejsca) => liczba(v, miejsca),
    opis: `Kurs ${w.kod} w wybranym okresie` });
}

function prognozy() {
  const w = stan.waluta!;
  const m = stan.indeks!.modele;
  $("#prognozy").innerHTML = `<thead><tr><th>Horyzont</th><th>Do dnia</th><th>Prognoza</th><th>Zmiana</th>
    <th>80% szans w zakresie</th><th>95% szans</th><th>Szansa spadku</th><th>Model</th></tr></thead><tbody>
    ${w.prognozy.map((p) => `<tr><th scope="row">${p.etykieta}</th><td>${data(p.data, false)}</td>
      <td class="liczba">${zl(p.srodek)}</td><td class="liczba">${procent(p.zmiana, 2, true)}</td><td class="liczba">${zl(p.d80)} – ${zl(p.g80)}</td>
      <td class="liczba">${zl(p.d95)} – ${zl(p.g95)}</td><td class="liczba">${procent(p.p_spadku, 0)}</td>
      <td class="model">${m[p.model]}</td></tr>`).join("")}</tbody>`;
}

function backtest() {
  const w = stan.waluta!;
  const i = stan.indeks!;
  const hs = Object.keys(i.horyzonty).map(Number);
  const komorka = (r: WierszBacktestu | undefined) => {
    if (!r) return "<td></td>";
    if (r.model === "naiwny") return `<td class="liczba">${procent(r.mape, 2)}</td>`;
    const istotny = r.p_dm < 0.05 && r.wzgledem_naiwnego < 1;
    return `<td class="liczba${istotny ? " istotny" : ""}${r.wzgledem_naiwnego > 1 ? " gorszy" : ""}"
      title="p = ${liczba(r.p_dm, 3)}">${procent((r.wzgledem_naiwnego - 1) * 100, 1, true)}</td>`;
  };
  const modele = Object.keys(i.modele);
  const okres = w.backtest_okres;
  $("#backtest").innerHTML = `<thead><tr><th>Model</th>${hs.map((h) => `<th>${i.horyzonty[h]}</th>`).join("")}</tr></thead>
    <tbody>${modele.map((m) => `<tr><th scope="row">${i.modele[m]}${m === "naiwny" ? "<small>błąd MAPE</small>" : ""}</th>
      ${hs.map((h) => komorka(w.backtest.find((r) => r.model === m && r.h === h))).join("")}</tr>`).join("")}
    <tr class="pokrycie"><th scope="row">Pokrycie przedziału 80% / 95%<small>jak często kurs w nim był</small></th>
      ${hs.map((h) => { const r = w.backtest.find((x) => x.model === "naiwny" && x.h === h)!;
        return `<td class="liczba">${procent(r.pokrycie80 * 100, 0)} / ${procent(r.pokrycie95 * 100, 0)}</td>`; }).join("")}</tr>
    </tbody>`;
  $("#backtest-opis").textContent =
    `${okres.punkty} prognoz z każdego modelu, startujących co ${okres.krok} sesji od ${data(okres.od)} do ${data(okres.do)}. ` +
    "Wiersz modelu naiwnego pokazuje średni błąd procentowy (MAPE), pozostałe: o ile błąd (MAE) był większy (+) lub mniejszy (−) niż naiwnego.";
  $("#backtest-wniosek").textContent = wniosekBacktestu(w.backtest, i.modele);
  const zKierunkiem = modele.filter((m) => w.backtest.some((r) => r.model === m && r.trafnosc != null));
  $("#kierunek").innerHTML = `<thead><tr><th>Model</th>${hs.map((h) => `<th>${i.horyzonty[h]}</th>`).join("")}</tr></thead>
    <tbody>${zKierunkiem.map((m) => `<tr><th scope="row">${i.modele[m]}</th>${hs.map((h) => {
      const r = w.backtest.find((x) => x.model === m && x.h === h);
      if (!r || r.trafnosc == null) return "<td></td>";
      const ist = r.p_kierunku != null && r.p_kierunku < 0.05;
      return `<td class="liczba${ist ? " istotny" : ""}${r.trafnosc < 0.5 ? " gorszy" : ""}">${procent(r.trafnosc * 100, 0)}</td>`;
    }).join("")}</tr>`).join("")}</tbody>`;
}

function analizy() {
  const a = stan.waluta!.analizy;
  const kod = stan.waluta!.kod;
  const k = a.strategia_kupno;
  const s = a.strategia_sprzedaz;
  const maks = Math.max(...a.dni_tygodnia.map((d) => Math.abs(d.odchylenie)), 0.01);
  $("#analizy").innerHTML = `
    <div class="karta">
      <h3>Czy czekanie na niski kurs pomagało?</h3>
      <p>Scenariusz: trzeba wymienić w ciągu miesiąca (21 sesji). Strategia: wymiana pierwszego dnia, gdy kurs jest
        „nisko” na tle 90 dni (percentyl do 20), a jeśli taki dzień nie nadejdzie, ostatniego dnia. Porównanie: wymiana od razu.
        ${k.n} okien od 2020 roku.</p>
      <dl class="liczby">
        <div><dt>Kupujący ${kod}: średnio</dt><dd>${procent(k.roznica, 2, true)}</dd><dd class="male">${procent(k.lepiej * 100, 0)} okien lepiej, ${procent(k.remis * 100, 0)} remis</dd></div>
        <div><dt>Sprzedający ${kod}: średnio</dt><dd>${procent(s.roznica, 2, true)}</dd><dd class="male">${procent(s.lepiej * 100, 0)} okien lepiej, ${procent(s.remis * 100, 0)} remis</dd></div>
      </dl>
      <p class="male">Dla kupującego minus oznacza taniej, dla sprzedającego plus oznacza więcej złotych. ${wniosekStrategii(k, s)}</p>
    </div>
    <div class="karta">
      <h3>Dzień tygodnia</h3>
      <p>Średnie odchylenie kursu od średniej z tego samego tygodnia, od 2020 roku.</p>
      <div class="slupki" role="table" aria-label="Odchylenie kursu wg dnia tygodnia">
        ${a.dni_tygodnia.map((d) => `<div class="slupek" role="row"><span role="cell">${d.dzien}</span>
          <span class="tor0" role="cell"><b style="${d.odchylenie < 0 ? "right:50%" : "left:50%"};width:${(Math.abs(d.odchylenie) / maks) * 50}%"></b></span>
          <span class="liczba" role="cell">${procent(d.odchylenie, 3, true)}</span></div>`).join("")}
      </div>
      <p class="male">${wniosekDniTygodnia(a.dni_tygodnia, stan.waluta!.tabela_c.marza_srednia)}</p>
    </div>`;
}

// Wlasne progi: zapis na urzadzeniu, komunikat na gorze, gdy kurs dojdzie do progu (dla wszystkich walut).
let progi: Progi = czytajProgi(localStorage.getItem("progi"));

function alertyProgow() {
  if (!stan.indeks) return;
  const t = sprawdzProgi(progi, stan.indeks.waluty);
  $("#progi-alert").hidden = t.length === 0;
  $("#progi-alert").innerHTML = t.map((x) => `<p><b>${x.kod} ${zl(x.kurs)} zł:</b> ${x.strona === "kupno"
    ? `kurs jest na Twoim progu kupna (${zl(x.prog)} zł) lub niżej`
    : `kurs jest na Twoim progu sprzedaży (${zl(x.prog)} zł) lub wyżej`}.</p>`).join("");
}

const HORYZONTY_PROGU: [number, string][] = [[5, "w tydzień"], [21, "w miesiąc"], [63, "w 3 miesiące"]];

function szanse(prog: number, strona: Strona): string {
  const kurs = stan.waluta!.historia.kurs;
  const p = HORYZONTY_PROGU.map(([h, opis]) => [szansaDojscia(kurs, prog, strona, h), opis] as const)
    .filter(([v]) => v != null);
  if (!p.length) return "";
  return ` <span class="szansa-progu">Szansa, że kurs dotknie progu: ${p.map(([v, opis]) =>
    `${opis} <strong>${v! < 1 ? "poniżej 1%" : procent(v!, 0)}</strong>`).join(", ")}.</span>`;
}

function mojProg() {
  const w = stan.waluta!;
  const p = progi[w.kod] ?? { kupno_ponizej: null, sprzedaz_powyzej: null };
  $<HTMLInputElement>("#prog-kupno").value = p.kupno_ponizej ? zl(p.kupno_ponizej) : "";
  $<HTMLInputElement>("#prog-sprzedaz").value = p.sprzedaz_powyzej ? zl(p.sprzedaz_powyzej) : "";
  const linie: string[] = [];
  const opis = (prog: number, strona: Strona) => {
    const s = stanProgu(w.sygnal.kurs, prog, strona);
    const co = strona === "kupno" ? "Kupno" : "Sprzedaż";
    return s.spelniony
      ? `${co}: kurs ${zl(w.sygnal.kurs)} zł jest już na progu ${zl(prog)} zł ${strona === "kupno" ? "lub niżej" : "lub wyżej"}.`
      : `${co}: do progu ${zl(prog)} zł kurs musi ${strona === "kupno" ? "spaść" : "wzrosnąć"} o ${procent(Math.abs(s.brakuje), 2)}.${szanse(prog, strona)}`;
  };
  if (p.kupno_ponizej) linie.push(opis(p.kupno_ponizej, "kupno"));
  if (p.sprzedaz_powyzej) linie.push(opis(p.sprzedaz_powyzej, "sprzedaz"));
  const kurs = w.historia.kurs;
  const k = progDlaSzansy(kurs, 50, "kupno", 21), s = progDlaSzansy(kurs, 50, "sprzedaz", 21);
  $("#prog-podpowiedz").innerHTML = k && s
    ? `Podpowiedź: w ciągu miesiąca kurs z szansą około 50% spadnie do <strong>${zl(k)} zł</strong>
      <button type="button" class="przycisk przycisk-maly" data-ustaw-prog="kupno_ponizej" data-wartosc="${k.toFixed(4)}">ustaw jako próg kupna</button>
      albo wzrośnie do <strong>${zl(s)} zł</strong>
      <button type="button" class="przycisk przycisk-maly" data-ustaw-prog="sprzedaz_powyzej" data-wartosc="${s.toFixed(4)}">ustaw jako próg sprzedaży</button>`
    : "";
  $("#progi-stan").innerHTML = linie.length
    ? linie.map((l) => `<li>${l}</li>`).join("")
    : `<li>Brak progu dla ${w.kod}. Kurs teraz: ${zl(w.sygnal.kurs)} zł.</li>`;
}

function ustawProg(pole: "kupno_ponizej" | "sprzedaz_powyzej", tekst: string) {
  const kod = stan.waluta!.kod;
  const x = czytajKwote(tekst);
  progi[kod] = { ...(progi[kod] ?? { kupno_ponizej: null, sprzedaz_powyzej: null }), [pole]: x > 0 ? x : null };
  localStorage.setItem("progi", JSON.stringify(progi));
  mojProg();
  alertyProgow();
}

// Sekcja "Co rusza kursem": rozklad ostatnich tygodni, sila wplywu, stabilnosc zwiazku i scenariusz.
let wybranyCzynnik = "";

function coRuszaKursem() {
  const w = stan.waluta!;
  const wp = w.wplyw;
  const sekcja = $("#wplyw");
  sekcja.hidden = !wp;
  if (!wp) return;
  const r = wp.regresja;
  $("#wplyw-wniosek").textContent = zdanieRozkladu(wp.rozklad, w.kod);
  rysujWplyw();
  $("#wplyw-model").textContent = `Regresja tygodniowych zmian kursu z ${r.n} sesji (od ${data(r.od)}); sąsiednie tygodnie ` +
    `nakładają się, więc niepewność liczona jest metodą Neweya-Westa. Czynniki tłumaczą ` +
    `${procent(r.r2 * 100, 0)} tygodniowych wahań kursu ${w.kod}. Pełna kropka: wpływ istotny statystycznie (p < 0,05); ` +
    `kreska: przedział 90%. Kurs w górę oznacza słabszego złotego.`;
  if (!wp.korelacje.some((k) => k.czynnik === wybranyCzynnik)) wybranyCzynnik = r.wspolczynniki[0]?.czynnik ?? wp.korelacje[0].czynnik;
  $("#wybor-czynnika").innerHTML = wp.korelacje.map((k) =>
    `<button type="button" data-czynnik="${k.czynnik}" aria-pressed="${k.czynnik === wybranyCzynnik}">${k.opis}</button>`).join("");
  rysujKorelacje();
  suwakiScenariusza();
}

// Wykresy SVG dostaja prawdziwa szerokosc kontenera, zeby napisy mialy staly rozmiar takze na telefonie.
function rysujWplyw() {
  const wp = stan.waluta?.wplyw;
  if (!wp) return;
  $("#wodospad").innerHTML = svgWodospad(wodospad(wp.rozklad), $("#wodospad").clientWidth || 560);
  $("#efekty").innerHTML = svgEfekty(wp.regresja.wspolczynniki, $("#efekty").clientWidth || 560);
}

function rysujKorelacje() {
  const k = stan.waluta?.wplyw?.korelacje.find((x) => x.czynnik === wybranyCzynnik);
  if (!k) return;
  rysuj($("#wykres-korelacji"), {
    linie: [{ nazwa: "Korelacja", kolor: "var(--seria)", x: k.kroczaca.daty.map(czas), y: k.kroczaca.wartosci }],
    formatY: (v, miejsca) => liczba(v, Math.max(1, miejsca)), wysokosc: 200,
    opis: `Korelacja tygodniowych zmian kursu z czynnikiem ${k.opis} w półrocznym oknie`,
  });
  $("#korelacja-opis").textContent = `Korelacja tygodniowych zmian kursu z czynnikiem „${k.opis}” w oknie pół roku. ` +
    `Ostatni rok: ${liczba(k.rok, 2)}, ostatnie 5 lat: ${liczba(k.piec_lat, 2)}. Zero to brak związku, ±1 to ruch w pełni wspólny.`;
}

function suwakiScenariusza() {
  const r = stan.waluta!.wplyw!.regresja;
  $("#scenariusz-suwaki").innerHTML = r.wspolczynniki.map((w) => {
    const krok = w.sd / 10;
    return `<label class="suwak"><span class="suwak-nazwa">${w.opis}</span>
      <input type="range" data-czynnik="${w.czynnik}" min="${(-3 * w.sd).toFixed(4)}" max="${(3 * w.sd).toFixed(4)}" step="${krok.toFixed(5)}" value="0">
      <output data-wartosc="${w.czynnik}">0</output></label>`;
  }).join("") + `<button type="button" id="scenariusz-zeruj" class="przycisk">Wyzeruj</button>`;
  liczScenariusz();
}

function liczScenariusz() {
  const w = stan.waluta!;
  const r = w.wplyw!.regresja;
  const ruchy: Record<string, number> = {};
  document.querySelectorAll<HTMLInputElement>("#scenariusz-suwaki input").forEach((i) => {
    ruchy[i.dataset.czynnik!] = Number(i.value);
    const c = r.wspolczynniki.find((x) => x.czynnik === i.dataset.czynnik)!;
    $(`[data-wartosc="${i.dataset.czynnik}"]`).textContent = Math.abs(Number(i.value)) < 1e-9 ? "bez zmian" : ruchCzynnika(Number(i.value), c.jednostka);
  });
  const sc = scenariusz(r.wspolczynniki, ruchy, r.reszta_sd);
  const kurs = w.sygnal.kurs;
  const nazwa = NAZWA_KROTKA[w.kod] ?? w.kod;
  $("#scenariusz-wynik").innerHTML = `Kurs ${nazwa} po tygodniu: <b>${procent(sc.srodek, 2, true)}</b>, czyli ok. <b>${zl(kurs * Math.exp(sc.srodek / 100))} zł</b>
    <span class="przygaszony">(80% szans: ${zl(kurs * Math.exp(sc.d80 / 100))}–${zl(kurs * Math.exp(sc.g80 / 100))} zł)</span>`;
}

// Sekcja "Decyzje o stopach": trzy panele (RPP, EBC, Fed) ze wspolna skala i tabela wynikow.
function decyzjeStop() {
  const w = stan.waluta!;
  const d = w.decyzje;
  $("#decyzje").hidden = !d;
  if (!d) return;
  $("#decyzje-wniosek").textContent = wniosekDecyzji(d.grupy, w.kod);
  rysujDecyzje();
  const istotny = (p: number) => (p < 0.05 ? ' class="liczba istotny"' : ' class="liczba"');
  $("#decyzje-tabela").innerHTML = `<thead><tr><th>Bank</th><th>Decyzje</th><th>Ile</th><th>Od</th>
      <th>Zmiana kursu w dniu decyzji</th><th>Po ${d.po} sesjach</th></tr></thead>
    <tbody>${d.grupy.map((g) => `<tr><td>${g.opis}</td><td>${g.kierunek === "podwyzka" ? "podwyżki" : "obniżki"}</td>
      <td class="liczba">${g.n}</td><td>${data(g.od, false)} ${g.od.slice(0, 4)}</td>
      <td${istotny(g.p_reakcja)}>${procent(g.reakcja, 2, true)} <span class="przygaszony">p = ${liczba(g.p_reakcja, 2)}</span></td>
      <td${istotny(g.p_po)}>${procent(g.po_miesiacu, 2, true)} <span class="przygaszony">p = ${liczba(g.p_po, 2)}</span></td></tr>`).join("")}</tbody>`;
}

function rysujDecyzje() {
  const d = stan.waluta?.decyzje;
  if (!d) return;
  const wszystkie = d.grupy.flatMap((g) => [...g.dol, ...g.gora]);
  const yMin = Math.floor(Math.min(...wszystkie, 0) * 2) / 2, yMax = Math.ceil(Math.max(...wszystkie, 0) * 2) / 2;
  const banki = [...new Set(d.grupy.map((g) => g.bank))];
  const kontener = $("#decyzje-panele");
  const szer = innerWidth > 860 ? (kontener.clientWidth - 24 * (banki.length - 1)) / banki.length : kontener.clientWidth;
  kontener.innerHTML = banki.map((b) => {
    const grupy = d.grupy.filter((g) => g.bank === b);
    const ile = grupy.map((g) => `${g.n} ${g.kierunek === "podwyzka" ? "podwyżek" : "obniżek"}`).join(", ");
    return `<figure class="panel-decyzji"><figcaption>${grupy[0].opis}</figcaption><p>${ile}</p>
      ${svgDecyzji(grupy, d.przed, d.po, yMin, yMax, szer)}</figure>`;
  }).join("");
}

// Sekcja "Zmiennosc rynku": wykres zmiennosci z 5 lat i kalibracja przedzialow wg warunkow na rynku.
function zmiennoscRynku() {
  const w = stan.waluta!;
  $("#zmiennosc-wniosek").textContent = wniosekZmiennosci(w.zmiennosc, w.kod);
  rysujZmiennosc();
}

function rysujZmiennosc() {
  const z = stan.waluta?.zmiennosc;
  if (!z) return;
  rysuj($("#wykres-zmiennosci"), {
    linie: [{ nazwa: "Zmienność", kolor: "var(--seria)", x: z.seria.daty.map(czas), y: z.seria.wartosci }],
    formatY: (v, miejsca) => `${liczba(v, Math.max(0, miejsca))}%`, wysokosc: 200,
    opis: "Zmienność kursu w skali roku z ostatnich 5 lat",
  });
  for (const h of [5, 21]) {
    const el = $(`#kalibracja-${h}`);
    el.innerHTML = svgKalibracji(z.kalibracja.filter((r) => r.h === h), el.clientWidth || 420);
  }
}

function stanDanych() {
  const sd = stan.indeks!.stan_danych;
  const sekcja = $("#zrodla");
  sekcja.hidden = !sd;
  if (!sd) return;
  $("#zrodla-wniosek").textContent = wniosekStanuDanych(sd);
  $("#zrodla-tabela").innerHTML = `<thead><tr><th>Dane</th><th>Źródło</th><th>Od roku</th><th>Ostatnia</th>
      <th>Stan</th></tr></thead>
    <tbody>${sd.zrodla.map((z) => `<tr><td>${z.opis}</td><td>${z.wydawca}</td><td class="liczba">${z.od.slice(0, 4)}</td>
      <td class="liczba">${z.ostatnia.slice(0, 4) === sd.zrodla[0].ostatnia.slice(0, 4) ? data(z.ostatnia, false) : data(z.ostatnia)}</td><td><span class="stan stan-${z.status === "opóźnione" ? "zle" : "ok"}">${z.opoznienie == null ? "przy decyzjach" : z.status}</span>
      ${z.opoznienie == null ? "" : `<span class="opoznienie">${opisOpoznienia(z.opoznienie)}</span>`}</td></tr>`).join("")}</tbody>`;
  $("#kontrole").innerHTML = sd.kontrole.map((k) =>
    `<li class="${k.wynik ? "ok" : "zle"}"><span class="stan stan-${k.wynik ? "ok" : "zle"}">${k.wynik ? "zaliczona" : "problem"}</span>
      ${k.opis}${k.szczegoly ? ` <span class="przygaszony">(${k.szczegoly})</span>` : ""}</li>`).join("");
}

function rekordowyRuch() {
  const r = stan.indeks!.stan_danych?.ruchy.find((x) => x.waluta === stan.waluta!.kod);
  $("#zrodla-ruch").textContent = r
    ? `Największa dzienna zmiana kursu ${stan.waluta!.kod} od 2012 roku: ${procent(r.zmiana, 2, true)} w dniu ${data(r.data)}. Kontrola skoku zatrzymuje dane przy zmianie powyżej 5%.`
    : "";
}

async function wybierz(kod: string) {
  try {
    stan.waluta = await pobierz<Waluta>(`${kod}.json`);
  } catch {
    $("#aktualizacja").textContent = `Brak zapisanych danych ${kod}. Połącz się z internetem.`;
    return;
  }
  history.replaceState(null, "", `#${kod}`);
  listaWalut();
  hero();
  przegladKursu();
  sygnal();
  wskazanie();
  mojProg();
  kalkulator();
  dziennikPorad();
  monitoringPrognoz();
  rysujWykresy();
  coRuszaKursem();
  decyzjeStop();
  zmiennoscRynku();
  rekordowyRuch();
  prognozy();
  backtest();
  analizy();
  document.title = `${kod}: ${zl(stan.waluta.sygnal.kurs)} zł · Kursy walut`;
}

// Sekcja "Na innych urzadzeniach": instrukcja dla tego urzadzenia na gorze, przycisk tam, gdzie przegladarka
// pozwala zainstalowac jednym kliknieciem (Chrome, Edge), i link do przeniesienia na telefon.
type ZdarzenieInstalacji = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> };

function instalacja() {
  const p = platforma(navigator.userAgent, navigator.maxTouchPoints ?? 0);
  const zainstalowana = matchMedia("(display-mode: standalone)").matches
    || (navigator as Navigator & { standalone?: boolean }).standalone === true;
  $("#instalacja-stan").textContent = zainstalowana
    ? "Korzystasz z zainstalowanej aplikacji. Tak dodasz ją na pozostałych urządzeniach:"
    : "Aplikację można dodać do ekranu początkowego lub Docka i otwierać jak zwykły program, bez sklepu z aplikacjami i za darmo.";
  $("#do-instalacji").hidden = zainstalowana;
  $("#do-instalacji").addEventListener("click", (e) => {
    e.preventDefault(); // bez zmiany #waluty w adresie
    $("#instalacja").scrollIntoView({ behavior: "smooth" });
  });
  $("#instrukcje").innerHTML = kolejnosc(p).map((k, i) => {
    const { tytul, tekst } = INSTRUKCJE[k as keyof typeof INSTRUKCJE];
    const tu = i === 0 && p !== "inne" && !zainstalowana;
    return `<li class="${tu ? "tu" : ""}"><b>${tytul}${tu ? " (to urządzenie)" : ""}:</b> ${tekst}</li>`;
  }).join("");

  const przycisk = $<HTMLButtonElement>("#zainstaluj");
  let zdarzenie: ZdarzenieInstalacji | null = null;
  addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    zdarzenie = e as ZdarzenieInstalacji;
    przycisk.hidden = false;
  });
  przycisk.addEventListener("click", async () => {
    if (!zdarzenie) return;
    await zdarzenie.prompt();
    await zdarzenie.userChoice;
    zdarzenie = null;
    przycisk.hidden = true;
  });
  addEventListener("appinstalled", () => (przycisk.hidden = true));

  const kopiuj = $<HTMLButtonElement>("#kopiuj-link");
  kopiuj.addEventListener("click", async () => {
    const adres = location.origin + location.pathname;
    try {
      await navigator.clipboard.writeText(adres);
      kopiuj.textContent = "Skopiowano";
    } catch {
      kopiuj.textContent = adres;
    }
    setTimeout(() => (kopiuj.textContent = "Kopiuj link"), 2500);
  });
}

// Spis sekcji po lewej (na szerokim ekranie): podswietla sekcje, ktora jest teraz na ekranie.
function spisSekcji() {
  const linki = new Map([...document.querySelectorAll<HTMLAnchorElement>(".spis a")].map((a) => [a.hash.slice(1), a]));
  const obs = new IntersectionObserver((wpisy) => {
    for (const w of wpisy) if (w.isIntersecting) {
      linki.forEach((a) => a.removeAttribute("aria-current"));
      const a = linki.get(w.target.id);
      a?.setAttribute("aria-current", "true");
      // w poziomym pasku (telefon) przewin spis tak, zeby aktywna sekcja byla widoczna
      const spis = a?.parentElement;
      if (a && spis && spis.scrollWidth > spis.clientWidth)
        spis.scrollTo({ left: a.offsetLeft - spis.clientWidth / 2 + a.offsetWidth / 2, behavior: "smooth" });
    }
  }, { rootMargin: "-30% 0px -60% 0px" });
  linki.forEach((_, id) => { const el = document.getElementById(id); if (el) obs.observe(el); });
}

async function start() {
  instalacja();
  ustawMotyw((localStorage.getItem("motyw") as "ciemny" | "jasny") ?? "ciemny");
  $("#motyw").addEventListener("click", () =>
    ustawMotyw(document.documentElement.dataset.motyw === "ciemny" ? "jasny" : "ciemny"));
  $("#waluty").addEventListener("click", (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>("button[data-kod]");
    if (b) wybierz(b.dataset.kod!);
  });
  const kwota = $<HTMLInputElement>("#kwota");
  kwota.value = localStorage.getItem("kwota") ?? kwota.value;
  kwota.addEventListener("input", () => { localStorage.setItem("kwota", kwota.value); if (stan.waluta) kalkulator(); });
  const marza = $<HTMLInputElement>("#marza");
  marza.value = localStorage.getItem("marza") ?? "";
  marza.addEventListener("input", () => { localStorage.setItem("marza", marza.value); if (stan.waluta) kalkulator(); });
  document.querySelectorAll<HTMLButtonElement>("[data-strona]").forEach((b) =>
    b.addEventListener("click", () => {
      stan.strona = b.dataset.strona as Strona;
      localStorage.setItem("strona", stan.strona);
      kalkulator();
    }));
  document.querySelectorAll<HTMLButtonElement>("[data-widok]").forEach((b) =>
    b.addEventListener("click", () => {
      stan.widok = b.dataset.widok as Widok;
      document.querySelectorAll("[data-widok]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      rysujWykresy();
    }));
  $<HTMLInputElement>("#prog-kupno").addEventListener("change", (e) => ustawProg("kupno_ponizej", (e.target as HTMLInputElement).value));
  $<HTMLInputElement>("#prog-sprzedaz").addEventListener("change", (e) => ustawProg("sprzedaz_powyzej", (e.target as HTMLInputElement).value));
  addEventListener("hashchange", () => { // link z #USD otwarty w juz dzialajacej aplikacji
    const kod = location.hash.slice(1).toUpperCase();
    if (kod !== stan.waluta?.kod && stan.indeks?.waluty.some((w) => w.kod === kod)) wybierz(kod);
  });
  $("#wybor-czynnika").addEventListener("click", (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>("[data-czynnik]");
    if (!b) return;
    wybranyCzynnik = b.dataset.czynnik!;
    document.querySelectorAll("#wybor-czynnika button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    rysujKorelacje();
  });
  $("#prog-podpowiedz").addEventListener("click", (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>("[data-ustaw-prog]");
    if (b) ustawProg(b.dataset.ustawProg as "kupno_ponizej" | "sprzedaz_powyzej", b.dataset.wartosc!.replace(".", ","));
  });
  $("#zakres-przegladu").addEventListener("click", (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>("[data-zakres]");
    if (!b) return;
    zakresPrzegladu = b.dataset.zakres ? Number(b.dataset.zakres) : null;
    localStorage.setItem("zakres", b.dataset.zakres ?? "");
    przegladKursu();
  });
  $("#scenariusz-suwaki").addEventListener("input", liczScenariusz);
  $("#scenariusz-suwaki").addEventListener("click", (e) => {
    if ((e.target as HTMLElement).id !== "scenariusz-zeruj") return;
    document.querySelectorAll<HTMLInputElement>("#scenariusz-suwaki input").forEach((i) => (i.value = "0"));
    liczScenariusz();
  });
  spisSekcji();
  let czekaj = 0;
  new ResizeObserver(() => {
    clearTimeout(czekaj);
    czekaj = window.setTimeout(() => {
      if (!stan.waluta) return;
      rysujWykresy();
      rysujPrzeglad();
      rysujWplyw();
      rysujKorelacje();
      rysujDecyzje();
      rysujZmiennosc();
      $("#rozklad-roku").innerHTML = svgRozkladu(stan.waluta.historia.kurs.slice(-252), stan.waluta.sygnal.kurs, $("#rozklad-roku").clientWidth);
    }, 120);
  }).observe($("#wykres"));
  const offline = () => ($("#offline").hidden = navigator.onLine);
  addEventListener("online", offline);
  addEventListener("offline", offline);
  offline();
  try {
    stan.indeks = await pobierz<Indeks>("index.json");
    const pl = new Date(new Date().toLocaleString("en-US", { timeZone: "Europe/Warsaw" })); // czas polski
    const dzis = `${pl.getFullYear()}-${String(pl.getMonth() + 1).padStart(2, "0")}-${String(pl.getDate()).padStart(2, "0")}`;
    const o = opisSwiezosci(stan.indeks.aktualizacja, dzis, pl.getHours());
    $("#aktualizacja").textContent = o.tekst;
    $("#aktualizacja").classList.toggle("ostrzezenie", o.ostrzezenie);
    alertyProgow();
    stanDanych();
    const zAdresu = location.hash.slice(1).toUpperCase();
    await wybierz(stan.indeks.waluty.some((w) => w.kod === zAdresu) ? zAdresu : stan.indeks.waluty[0].kod);
  } catch {
    $("#sygnal").innerHTML = "<p>Brak danych. Połącz się z internetem i odśwież stronę.</p>";
  }
  if ("serviceWorker" in navigator && import.meta.env.PROD) navigator.serviceWorker.register("sw.js");
}

start();
