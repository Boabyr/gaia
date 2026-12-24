import type { Schnapsfarbe } from "../typen";

const BILDER = import.meta.glob<string>("./kartenbilder/deutsch/*.webp", { eager: true, import: "default" });
const bild = (name: string) => BILDER[`./kartenbilder/deutsch/${name}.webp`];

export const FARBE: Record<Schnapsfarbe, string> = { eichel: "Eichel", laub: "Laub", herz: "Herz", schelle: "Schelle" };
const WERT: Record<string, string> = { A: "Ass", X: "Zehner", K: "König", O: "Ober", U: "Unter" };
const ZEHN = [[34, 27], [66, 27], [50, 42], [34, 58], [66, 58], [34, 92], [66, 92], [50, 108], [34, 123], [66, 123]];
const PAPIER = "#fff8e6", TINTE = "#1c2740";

export function schnapsname(karte: string): string {
  const [f, w] = karte.split("-");
  return `${FARBE[f as Schnapsfarbe]}-${WERT[w]}`;
}

export const Farbzeichen = ({ farbe }: { farbe: Schnapsfarbe }) => <img className="farbzeichen" src={bild(farbe)} alt="" />;

/** Doppeldeutsche aus der Schule: Unter sind Schüler:innen, Ober Lehrkräfte, Könige die Direktion. */
export function Schnapskarte({ karte }: { karte: string }) {
  const [f, w] = karte.split("-");
  const ecke = <>
    <text x="14" y="25" textAnchor="middle" fontFamily="Patrick Hand" fontSize="21" fill={TINTE}>{w}</text>
    {w !== "A" && w !== "X" && <image href={bild(f)} x="6.5" y="28" width="15" height="16" />}
  </>;
  // Bildkarten sind doppelt: oben und, auf den Kopf gestellt, unten
  const haelfte = <>
    {"KOU".includes(w) && <image href={bild(karte)} x={karte === "schelle-O" ? 23 : 18} y="11" width="74" height="64" preserveAspectRatio="xMidYMax" />}
    {ecke}
  </>;
  return (
    <svg className="karte" viewBox="0 0 100 150" role="img" aria-label={schnapsname(karte)}>
      <rect width="100" height="150" rx="9" fill={PAPIER} />
      <rect x="5" y="5" width="90" height="140" rx="5" fill="none" stroke={TINTE} strokeWidth=".9" />
      {w === "X" && ZEHN.map(([x, y]) => <image key={`${x}-${y}`} href={bild(f)} x={x - 10} y={y - 10} width="20" height="20" transform={y > 75 ? `rotate(180 ${x} ${y})` : undefined} />)}
      {w === "A" && <><image href={bild(f)} x="38" y="9" width="24" height="25" /><image href={bild(karte)} x="9" y="37" width="82" height="98" /></>}
      {haelfte}
      <g transform="rotate(180 50 75)">{haelfte}</g>
      {"KOU".includes(w) && <path d="M5 75h90" stroke={TINTE} strokeWidth="1.3" />}
    </svg>
  );
}
