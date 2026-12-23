import type { Fachfarbe } from "../typen";
import biologie from "./kartenbilder/biologie.webp";
import chemie from "./kartenbilder/chemie.webp";
import frei from "./kartenbilder/frei.webp";
import katze from "./kartenbilder/katze.webp";
import mathe from "./kartenbilder/mathe.webp";
import physik from "./kartenbilder/physik.webp";
import plus2 from "./kartenbilder/plus2.webp";
import tausch from "./kartenbilder/tausch.webp";
import test from "./kartenbilder/test.webp";
import vertretung from "./kartenbilder/vertretung.webp";

/** Karten wie alte Schulwandtafeln: Farbe und Bild zeigen das Fach, links oben steht der Wert. */
export const FACH: Record<Fachfarbe, { name: string; farbe: string; dunkel: string; bild: string }> = {
  mathe: { name: "Mathe", farbe: "#2f7fd0", dunkel: "#123b73", bild: mathe },
  physik: { name: "Physik", farbe: "#d9442f", dunkel: "#7c1a10", bild: physik },
  biologie: { name: "Biologie", farbe: "#4bb031", dunkel: "#0f4d2a", bild: biologie },
  chemie: { name: "Chemie", farbe: "#f0b52a", dunkel: "#7a5200", bild: chemie },
};
const SONDER: Record<string, { name: string; bild: string }> = {
  frei: { name: "Freistunde", bild: frei },
  tausch: { name: "Stundentausch", bild: tausch },
  plus2: { name: "Hausübung", bild: plus2 },
  vertretung: { name: "Vertretung", bild: vertretung },
  test: { name: "Überraschungstest", bild: test },
};
const PAPIER = "#fff8e6", TINTE = "#1c2740";

export function kartenname(karte: string): string {
  const [fach, wert] = karte.split("-");
  return wert ? `${FACH[fach as Fachfarbe].name} ${SONDER[wert]?.name ?? wert}` : SONDER[fach].name;
}

/** Der Wert in der Ecke: Zahl, +2, +4 oder ein Zeichen. */
function Ecke({ wert, farbe }: { wert: string; farbe: string }) {
  const zeichen: Record<string, string> = {
    frei: "M-8-4H4V3q0 5-5 5h-2q-5 0-5-5zM4-2h2q3 0 3 3t-3 3h-2M-5-7q-2-2 0-4M0-7q-2-2 0-4",
    tausch: "M-9-3H7M3-7l4 4-4 4M9 5H-7M-3 1l-4 4 4 4",
    vertretung: "M-8-7H-1Q0-7 0-5 0-7 1-7H8V6H1Q0 6 0 8 0 6-1 6H-8ZM0-5V7",
  };
  const text = { plus2: "+2", test: "+4" }[wert] ?? wert;
  const breite = text.startsWith("+") ? 37 : 29;
  return (
    <>
      <rect x="6" y="6" width={breite} height="29" rx="14.5" fill={PAPIER} stroke={farbe} strokeWidth="1.7" />
      {zeichen[wert]
        ? <path d={zeichen[wert]} transform="translate(20.5 20.5)" fill="none" stroke={farbe} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        : <text x={6 + breite / 2} y="29.5" textAnchor="middle" fontFamily="Patrick Hand" fontSize={text.startsWith("+") ? 24 : 29} fill={farbe}>{text}</text>}
      {/* Damit sich 6 und 9 nicht verwechseln lassen */}
      {(wert === "6" || wert === "9") && <path d="M15.5 32h10" stroke={farbe} strokeWidth="1.8" strokeLinecap="round" />}
    </>
  );
}

export function Karte({ karte, wunsch }: { karte: string; wunsch?: Fachfarbe }) {
  const [teil, w] = karte.split("-");
  const fach = w ? (teil as Fachfarbe) : wunsch;
  const wert = w ?? teil;
  const { name, bild } = SONDER[wert] ?? FACH[fach!];
  const dunkel = fach ? FACH[fach].dunkel : TINTE;
  return (
    <svg className="karte" viewBox="0 0 100 150" role="img" aria-label={kartenname(karte) + (wunsch && !w ? `, gewünscht ist ${FACH[wunsch].name}` : "")}>
      <rect width="100" height="150" rx="9" fill={PAPIER} />
      {fach ? <rect x="4" y="4" width="92" height="142" rx="6" fill={FACH[fach].farbe} /> : <>
        <path d="M50 4H10a6 6 0 0 0-6 6v60h46z" fill={FACH.mathe.farbe} />
        <path d="M50 4h40a6 6 0 0 1 6 6v60H50z" fill={FACH.physik.farbe} />
        <path d="M4 70h46v60H4z" fill={FACH.biologie.farbe} />
        <path d="M50 70h46v60H50z" fill={FACH.chemie.farbe} />
      </>}
      <circle cx="50" cy="77" r="42" fill={PAPIER} opacity={fach ? 0.32 : 0.55} />
      <image href={bild} x="7" y="41" width="86" height="72" />
      <path d="M4 127h92v13a6 6 0 0 1-6 6H10a6 6 0 0 1-6-6z" fill={dunkel} />
      <text x="50" y="140" textAnchor="middle" fontFamily="Andika" fontWeight="700" fontSize={name.length > 14 ? 8.2 : 9.6} fill={PAPIER}>{name}</text>
      <Ecke wert={wert} farbe={dunkel} />
    </svg>
  );
}

/** Rückseite: Die Schulkatze verschläft die letzte Stunde. */
export function Rueckseite({ text = "Letzte Stunde" }: { text?: string }) {
  return (
    <svg className="karte" viewBox="0 0 100 150" aria-hidden>
      <rect width="100" height="150" rx="9" fill={PAPIER} />
      <rect x="4" y="4" width="92" height="142" rx="6" fill={TINTE} />
      <rect x="8" y="8" width="84" height="134" rx="4" fill="none" stroke="#d9a441" strokeWidth="1.2" />
      <circle cx="50" cy="66" r="36" fill={PAPIER} />
      <image href={katze} x="19" y="36" width="62" height="60" />
      <text x="50" y="127" textAnchor="middle" fontFamily="Patrick Hand" fontSize="16" fill={PAPIER}>{text}</text>
    </svg>
  );
}
