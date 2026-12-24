import { useState, type ReactNode } from "react";
import { useZimmer } from "../kontext";
import { Feld, Heft, Knopf, Person } from "../teile";
import type { GalgenSicht, KaeseSicht, LetzteStundeSicht, RechnenSicht, SchnapsSicht, SlfSicht, SpielBasis, Spielart, Tisch, TischKurz } from "../typen";
import { Galgen } from "./Galgen";
import { Kaesekaestchen } from "./Kaesekaestchen";
import { Karte } from "./Karte";
import { Kopfrechnen } from "./Kopfrechnen";
import { LetzteStunde } from "./LetzteStunde";
import { Schnapsen } from "./Schnapsen";
import { Schnapskarte } from "./Schnapskarte";
import { StadtLandFluss } from "./StadtLandFluss";

const faecher = (...karten: string[]) => <span className="faecherbild">{karten.map((k) => <Schnapskarte key={k} karte={k} />)}</span>;
const GRUNDREGELN = [
  "Ass 11, Zehner 10, König 4, Ober 3, Unter 2. Wer zuerst 66 Augen hat, gewinnt das Blatt, das passiert von selbst.",
  "König und Ober einer Farbe bringen angesagt 20 Augen, in Trumpf 40. Sie zählen, sobald du einen Stich hast.",
];
const REIZEN = [
  "Vorhand sieht drei Karten und wählt den Trumpf. Danach darf jede Person etwas Höheres ansagen, vom Bettler bis zum Herrenschnapser. Was es gibt, steht mit Erklärung auf den Knöpfen.",
  "Farbe bekennen, sonst Trumpf, und immer stechen, wenn es geht.",
  "Kontra verdoppelt. Es geht bis zum Ende des ersten Stichs, Rekontra bis zum zweiten, Subkontra bis zum dritten.",
];

const ANGEBOT: Record<Spielart, { text: string; bild: ReactNode; regeln: string[] }> = {
  letzte_stunde: {
    text: "Karten ablegen nach Fach oder Zahl. Wer nur noch eine hat, ruft „Letzte Stunde!“.",
    bild: <span className="faecherbild"><Karte karte="mathe-7" /><Karte karte="biologie-plus2" /><Karte karte="vertretung" /></span>,
    regeln: [
      "Leg eine Karte, die zum Fach oder zur Zahl passt. Geht nichts, zieh eine.",
      "Freistunde: Die nächste Person setzt aus. Stundentausch: Die Richtung dreht sich um.",
      "Hausübung: zwei Karten ziehen. Überraschungstest: vier Karten ziehen, und du wünschst dir das Fach.",
      "Vertretung passt immer, du bestimmst das Fach.",
      "Mit der vorletzten Karte sagst du „Letzte Stunde!“ an. Vergisst du es und jemand erwischt dich, ziehst du zwei.",
    ],
  },
  schnapsen: {
    text: "Der Klassiker zu zweit, mit Doppeldeutschen aus der Schule. Ein Bummerl geht auf sieben Punkte.",
    bild: faecher("eichel-O", "laub-A", "schelle-U"),
    regeln: [
      ...GRUNDREGELN,
      "Solange der Talon offen ist, darfst du alles legen und ziehst nach jedem Stich nach. Danach gilt: Farbe bekennen und stechen, wenn es geht.",
      "Beim Ausspielen kannst du den Trumpf-Unter gegen die offene Karte tauschen oder zudrehen. Schaffst du nach dem Zudrehen die 66 nicht, bekommt die andere Seite zwei oder drei Punkte.",
      "Ein Punkt pro Blatt, zwei gegen weniger als 33 Augen, drei gegen keinen Stich. Ohne 66 zählt der letzte Stich.",
    ],
  },
  dreierschnapsen: {
    text: "Eine Person spielt gegen die anderen zwei. Mit Talon, Ansagen und Kontra, ein Bummerl geht auf 24.",
    bild: faecher("schelle-K", "herz-U", "eichel-A"),
    regeln: [
      ...GRUNDREGELN, ...REIZEN,
      "Wer spielt, tauscht zwei Karten mit dem Talon oder spielt ohne ihn für einen Punkt mehr.",
      "Verliert die Person, die spielt, bekommen beide anderen die Punkte.",
    ],
  },
  bauernschnapsen: {
    text: "Zu viert in zwei Teams, wer sich gegenübersitzt, spielt zusammen. Ein Bummerl geht auf 24.",
    bild: faecher("laub-K", "herz-O", "schelle-A"),
    regeln: [...GRUNDREGELN, ...REIZEN, "Beim Schnapser und beim Gang zählen nur die eigenen Stiche, auch der Partner darf nicht stechen. Beim Bettler setzt der Partner aus."],
  },
  galgen: {
    text: "Gemeinsam ein Wort erraten. Oder du denkst dir eines aus und lässt die anderen raten.",
    bild: <svg viewBox="0 0 90 60" className="mini"><rect width="90" height="60" fill="#1f4d3a" /><path d="M14 52h20M24 52V10h24v8M48 18a6 6 0 1 0 .1 0M48 30v12M48 33l-8 6M48 33l8 6M62 46h7M74 46h7" stroke="#fff" strokeWidth="2.5" fill="none" strokeLinecap="round" /></svg>,
    regeln: ["Tippe auf Buchstaben oder rate gleich das ganze Wort.", "Beim neunten Fehler ist die Zeichnung fertig und das Wort verloren."],
  },
  stadt_land_fluss: {
    text: "Drei Runden, sechs Spalten, darunter Schulsachen und Ausreden fürs Zuspätkommen.",
    bild: <span className="buchstabenbild">S</span>,
    regeln: [
      "Schreib zu jedem Begriff etwas mit dem gezogenen Buchstaben. Wer alles hat, ruft Stopp.",
      "Danach prüft ihr die Antworten. Stimmt mehr als die Hälfte der anderen dagegen, zählt sie nicht.",
      "20 Punkte für die einzige Antwort in einer Spalte, 10 für eine eigene, 5 für eine doppelte.",
    ],
  },
  kaesekaestchen: {
    text: "Der Klassiker aus der letzten Reihe. Wer ein Kästchen schließt, bekommt es und zieht weiter.",
    bild: <svg viewBox="0 0 90 60" className="mini"><g stroke="#cfe0ee">{[10, 20, 30, 40, 50].map((y) => <path key={y} d={`M0 ${y}H90`} />)}{[10, 20, 30, 40, 50, 60, 70, 80].map((x) => <path key={x} d={`M${x} 0V60`} />)}</g><rect x="20" y="10" width="20" height="20" fill="#2f6fbf55" /><path d="M20 10h20v20H20zM40 30h20M60 30v20" stroke="#1f3a7a" strokeWidth="3" fill="none" strokeLinecap="round" /></svg>,
    regeln: ["Zieh reihum einen Strich zwischen zwei Punkten.", "Der vierte Strich macht das Kästchen zu deinem, und du bist gleich noch einmal dran."],
  },
  kopfrechnen: {
    text: "60 Sekunden, dieselben Aufgaben für alle, und sie werden schwerer.",
    bild: <span className="rechenbild">7 × 8</span>,
    regeln: ["Tippe das Ergebnis und drück Enter. Falsche Antworten kosten nichts außer Zeit."],
  },
};

export function Spiele({ tisch, tische }: { tisch: Tisch | null; tische: TischKurz[] }) {
  return tisch ? <AmTisch tisch={tisch} /> : <Auswahl tische={tische} />;
}

function Auswahl({ tische }: { tische: TischKurz[] }) {
  const { stand: { spiele }, tu, name } = useZimmer();
  return (
    <Heft titel="Spiele" rand={
      <section>
        <h2>Bestenliste Kopfrechnen</h2>
        {spiele.kopfrechnen.length === 0 && <p className="leer">Noch kein Rekord. Eine Runde dauert eine Minute.</p>}
        <ol className="rang">{spiele.kopfrechnen.map(([uid, n]) => <li key={uid}><Person uid={uid} /><b>{n}</b></li>)}</ol>
      </section>
    }>
      {tische.length > 0 && <>
        <h2>Offene Tische</h2>
        <ul className="aufgaben">{tische.map((t) => (
          <li key={t.nr}><span><b>{spiele.regeln[t.art].name}</b><small>{t.leute.map(name).join(", ")}{t.laeuft && ", läuft gerade"}</small></span>
            <Knopf disabled={!t.platz} tu={() => tu("tisch_dazu", { nr: t.nr })}>{!t.platz ? "Voll" : t.laeuft ? "Zuschauen und warten" : "Mitspielen"}</Knopf></li>
        ))}</ul>
      </>}
      <p>Der erste Sieg am Tag bringt je Spiel {spiele.xp} XP und {spiele.coins} Coins.</p>
      <ul className="spielregal">
        {(Object.keys(ANGEBOT) as Spielart[]).map((art) => {
          const { name: titel, min, max } = spiele.regeln[art];
          return (
            <li key={art} className={art}>
              <div className="spielbild" aria-hidden>{ANGEBOT[art].bild}</div>
              <div><h2>{titel}</h2><p>{ANGEBOT[art].text}</p><small>{min === max ? min : `${min === 1 ? "Allein oder" : min} bis ${max}`} Personen</small></div>
              <Knopf tu={() => tu("tisch_neu", { art })}>Tisch aufmachen</Knopf>
            </li>
          );
        })}
      </ul>
    </Heft>
  );
}

function AmTisch({ tisch: t }: { tisch: Tisch }) {
  const { stand: { ich, spiele }, tu, name } = useZimmer();
  const gastgeber = t.gastgeber === ich.uid;
  const s = t.spiel as SpielBasis | null;
  const zuschauer = t.laeuft && !s!.leute.includes(ich.uid);
  const titel = spiele.regeln[t.art].name;
  return (
    <div className={`tisch ${t.art}${t.art.endsWith("schnapsen") ? " schnapstisch" : ""}`}>
      <header>
        <h1>{titel}</h1>
        {zuschauer && <p>Du schaust zu. In der nächsten Runde bist du dabei.</p>}
        <Knopf className="leise" tu={() => tu("tisch_weg")}>Tisch verlassen</Knopf>
      </header>
      {s && !t.laeuft && <p className="ergebnis">{ergebnis(t.art, s, ich.uid, name)}</p>}
      {s && <div className="spielfeld">
        {t.art === "letzte_stunde" && <LetzteStunde s={s as LetzteStundeSicht} />}
        {t.art.endsWith("schnapsen") && <Schnapsen s={s as SchnapsSicht} />}
        {t.art === "galgen" && <Galgen s={s as GalgenSicht} />}
        {t.art === "stadt_land_fluss" && <StadtLandFluss s={s as SlfSicht} />}
        {t.art === "kaesekaestchen" && <Kaesekaestchen s={s as KaeseSicht} />}
        {t.art === "kopfrechnen" && <Kopfrechnen s={s as RechnenSicht} />}
      </div>}
      {!t.laeuft && (
        <section className="warten">
          <h2>Am Tisch</h2>
          <ul className="gaeste">
            {t.leute.map((u) => <li key={u}><Person uid={u}>{t.siege[u] ? `${t.siege[u]} gewonnen` : u === t.gastgeber ? "hat aufgemacht" : ""}</Person></li>)}
            {Array.from({ length: t.computer }, (_, i) => <li key={i}><Person uid={`pc${i + 1}`}>Computer{t.siege[`pc${i + 1}`] ? `, ${t.siege[`pc${i + 1}`]} gewonnen` : ""}</Person></li>)}
          </ul>
          {gastgeber ? <Start t={t} nochmal={!!s} /> : <p>{name(t.gastgeber)} startet die {s ? "nächste " : ""}Runde.</p>}
          {!t.eingeladen && t.leute.length < t.max && <Knopf className="leise" tu={() => tu("tisch_einladen")}>Im Chat einladen</Knopf>}
          <details open={!s}><summary>So geht es</summary><ul className="regeln">{ANGEBOT[t.art].regeln.map((r) => <li key={r}>{r}</li>)}</ul></details>
        </section>
      )}
    </div>
  );
}

function ergebnis(art: Spielart, s: SpielBasis, ich: string, name: (u: string) => string): string {
  const sieger = s.sieger ?? [];
  if (art === "galgen") {
    const g = s as GalgenSicht;
    return sieger.length === 0 || sieger[0] === g.steller ? `Nicht erraten. Das Wort war „${g.wort.join("")}“.` : "Erraten!";
  }
  if (!sieger.length) return "Diesmal hat niemand gewonnen.";
  if (sieger.length === 1) return sieger[0] === ich ? "Du hast gewonnen!" : `${name(sieger[0])} hat gewonnen.`;
  if (art.endsWith("schnapsen")) return sieger.includes(ich) ? `Gewonnen, zusammen mit ${sieger.filter((u) => u !== ich).map(name).join(" und ")}!` : `${sieger.map(name).join(" und ")} haben gewonnen.`;
  return `Unentschieden zwischen ${sieger.map((u) => (u === ich ? "dir" : name(u))).join(" und ")}.`;
}

function Start({ t, nochmal }: { t: Tisch; nochmal: boolean }) {
  const { stand: { spiele }, tu } = useZimmer();
  const [fach, setFach] = useState("");
  const [wort, setWort] = useState("");
  const [hinweis, setHinweis] = useState("");
  const zuWenig = t.leute.length + t.computer < t.min;
  const platz = Math.min(3, t.max - t.leute.length);
  return (
    <div className="start">
      {t.mit_computer && (
        <div className="knopfreihe"><span>Computer am Tisch</span>
          <div className="umschalter" role="group" aria-label="Computer am Tisch">
            {Array.from({ length: platz + 1 }, (_, n) => <button key={n} type="button" aria-pressed={n === t.computer} onClick={() => tu("tisch_computer", { anzahl: n })}>{n}</button>)}
          </div>
        </div>
      )}
      {t.art === "galgen" && <>
        {!wort && <Feld text="Thema"><select value={fach} onChange={(e) => setFach(e.target.value)}><option value="">Gemischt</option>{spiele.faecher.map((f) => <option key={f}>{f}</option>)}</select></Feld>}
        {t.leute.length > 1 && <div className="nebeneinander">
          <Feld text="Oder dein eigenes Wort"><input value={wort} maxLength={30} autoComplete="off" onChange={(e) => setWort(e.target.value)} /></Feld>
          {wort && <Feld text="Hinweis (wenn du magst)"><input value={hinweis} maxLength={80} onChange={(e) => setHinweis(e.target.value)} /></Feld>}
        </div>}
      </>}
      <Knopf className="gross" disabled={zuWenig} tu={async () => { if (await tu("tisch_start", { fach, wort, hinweis })) { setWort(""); setHinweis(""); } }}>
        {nochmal ? "Noch eine Runde" : "Los geht es"}
      </Knopf>
      {zuWenig && <p>Hier braucht es mindestens {t.min} am Tisch.{t.mit_computer ? " Nimm einen Computer dazu oder lade jemanden ein." : " Lade jemanden im Chat ein."}</p>}
    </div>
  );
}
