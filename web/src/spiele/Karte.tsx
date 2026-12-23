import type { Fachfarbe } from "../typen";

/** Karten als Schulhefte: Umschlag in der Farbe des Fachs, Etikett mit der Zahl. */
export const FACH: Record<Fachfarbe, { name: string; farbe: string; dunkel: string }> = {
  chemie: { name: "Chemie", farbe: "#2a9458", dunkel: "#17693b" },
  physik: { name: "Physik", farbe: "#2f6fbf", dunkel: "#1b4a8c" },
  mathe: { name: "Mathe", farbe: "#d4402f", dunkel: "#9b2517" },
  musik: { name: "Musik", farbe: "#eeb422", dunkel: "#a87400" },
};
const FAECHER = Object.keys(FACH) as Fachfarbe[];
const SONDER: Record<string, string> = {
  frei: "Freistunde", tausch: "Stundentausch", plus2: "Hausübung", vertretung: "Vertretung", test: "Überraschungstest",
};

export function kartenname(karte: string): string {
  const [fach, wert] = karte.split("-");
  return wert ? `${FACH[fach as Fachfarbe].name} ${SONDER[wert] ?? wert}` : SONDER[fach];
}

function Muster({ fach }: { fach: Fachfarbe }) {
  const d = FACH[fach].dunkel;
  const orte = [[16, 18], [50, 12], [84, 20], [14, 124], [50, 132], [86, 122]];
  return (
    <g fill="none" stroke={d} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" opacity=".75">
      {orte.map(([x, y]) => (
        <g key={`${x}-${y}`} transform={`translate(${x} ${y})`}>
          {fach === "chemie" && <path d="M-3-8v6l-7 11h20l-7-11v-6M-5-8h10M-6 4h12" />}
          {fach === "physik" && <><ellipse rx="11" ry="4.5" transform="rotate(35)" /><ellipse rx="11" ry="4.5" transform="rotate(-35)" /><circle r="1.6" fill={d} /></>}
          {fach === "mathe" && <path d="M-9 8h18l-18-16zM-5 4h5l-5-5z" />}
          {fach === "musik" && <><path d="M-4 6V-8l11-2V4" /><circle cx="-7" cy="6" r="3" fill={d} /><circle cx="4" cy="4" r="3" fill={d} /></>}
        </g>
      ))}
    </g>
  );
}

function Zeichen({ wert }: { wert: string }) {
  const strich = { fill: "none", stroke: "#1f3a7a", strokeWidth: 4, strokeLinecap: "round", strokeLinejoin: "round" } as const;
  switch (wert) {
    case "frei":      // Kaffeetasse
      return <g {...strich}><path d="M-15-5h25v12q0 9-9 9h-7q-9 0-9-9zM10-1h5q6 0 6 6t-6 6h-5" /><path d="M-8-13q-4-4 0-8M3-13q-4-4 0-8" strokeWidth="3" /></g>;
    case "tausch":
      return <g {...strich}><path d="M-17-7h31l-8-8M17 8h-31l8 8" /></g>;
    case "plus2":
      return <text y="13" textAnchor="middle" fontFamily="Patrick Hand" fontSize="42" fill="#c22e1e">+2</text>;
    case "test":
      return <text y="13" textAnchor="middle" fontFamily="Patrick Hand" fontSize="42" fill="#c22e1e">+4</text>;
    case "vertretung":
      return <text y="15" textAnchor="middle" fontFamily="Patrick Hand" fontSize="46" fill="#1f3a7a">?</text>;
    default:
      return <text y="17" textAnchor="middle" fontFamily="Patrick Hand" fontSize="54" fill="#1f3a7a">{wert}</text>;
  }
}

export function Karte({ karte, wunsch }: { karte: string; wunsch?: Fachfarbe }) {
  const [teil, w] = karte.split("-");
  const fach = w ? (teil as Fachfarbe) : wunsch;
  const wert = w ?? teil;
  const unter = SONDER[wert] ?? (fach ? FACH[fach].name : "");
  return (
    <svg className="karte" viewBox="0 0 100 144" role="img" aria-label={kartenname(karte) + (wunsch && !w ? `, gewünscht ist ${FACH[wunsch].name}` : "")}>
      {w || wunsch ? <rect width="100" height="144" rx="7" fill={FACH[fach!].farbe} />
        : <g><clipPath id="ecke"><rect width="100" height="144" rx="7" /></clipPath><g clipPath="url(#ecke)">{FAECHER.map((f, i) => <rect key={f} x={(i % 2) * 50} y={i > 1 ? 72 : 0} width="50" height="72" fill={FACH[f].farbe} />)}</g></g>}
      {w && <Muster fach={fach!} />}
      <rect width="8" height="144" rx="3" fill="#00000038" />
      <g transform="translate(52 72)">
        <rect x="-37" y="-39" width="74" height="78" rx="4" fill="#fff" />
        <path d="M-31 21h62" stroke="#b9cfe2" strokeWidth="1.4" />
        <g transform="translate(0 -9)"><Zeichen wert={wert} /></g>
        <text y="33" textAnchor="middle" fontFamily="Andika" fontWeight="700" fontSize={unter.length > 14 ? 7.6 : unter.length > 10 ? 9 : 11} fill="#1f3a7a">{unter}</text>
      </g>
      <rect x=".75" y=".75" width="98.5" height="142.5" rx="6.5" fill="none" stroke="#0003" strokeWidth="1.5" />
    </svg>
  );
}

/** Rückseite: eine kleine Tafel mit Schuluhr kurz vor Schluss. */
export function Rueckseite() {
  return (
    <svg className="karte" viewBox="0 0 100 144" aria-hidden>
      <rect width="100" height="144" rx="7" fill="#a9794a" /><rect x="7" y="7" width="86" height="130" rx="3" fill="#1f4d3a" />
      <g fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round"><circle cx="50" cy="62" r="25" /><path d="M50 62V45M50 62l-13-7" /></g>
      {[0, 90, 180, 270].map((w) => <path key={w} d="M50 40v4" stroke="#fff" strokeWidth="2" transform={`rotate(${w} 50 62)`} />)}
      <text x="50" y="112" textAnchor="middle" fontFamily="Patrick Hand" fontSize="17" fill="#fff">Letzte Stunde</text>
    </svg>
  );
}
