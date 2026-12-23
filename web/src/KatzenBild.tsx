import type { Fell, Pflege } from "./typen";

/** Grundfarbe, Schatten und Flecken je Fell. */
const FELL: Record<Fell, [string, string, string]> = {
  grau: ["#8d97a3", "#6d7784", "#6d7784"],
  rot: ["#e8924a", "#c96f2a", "#c96f2a"],
  schwarz: ["#3a3d47", "#24262e", "#3a3d47"],
  weiss: ["#f6f4f0", "#d5d6da", "#f6f4f0"],
  dreifarbig: ["#f6f4f0", "#d98a45", "#4a4650"],
};
const GROESSE: Record<string, number> = { Kitten: 0.72, Jungkatze: 0.87, "Erwachsene Katze": 1, Senior: 1.04 };

export function KatzenBild({ fell, phase, gesund, schlaeft, muerrisch, aktion, nacht }: {
  fell: Fell; phase: string; gesund: boolean; schlaeft: boolean; muerrisch: boolean; aktion: Pflege | null; nacht: boolean;
}) {
  const [farbe, schatten, fleck] = FELL[fell];
  const laune = schlaeft ? "schläft" : !gesund ? "ist krank" : muerrisch ? "schaut mürrisch" : "ist wach";
  const zu = schlaeft || aktion === "kuscheln";
  return (
    <svg className={`katzenbild ${aktion ?? ""} ${schlaeft ? "schlaeft" : ""}`} viewBox="0 0 640 400" role="img"
      aria-label={`Deine Katze sitzt am Fensterbrett im Lehrerzimmer und ${laune}.`}>
      <rect width="640" height="400" fill="#dfe9ee" />
      <rect y="318" width="640" height="82" fill="#c9d6dd" />

      {/* Fenster mit Schulhof */}
      <g>
        <rect x="176" y="28" width="288" height="236" fill="#fff" />
        <rect x="188" y="40" width="264" height="212" fill={nacht ? "#1c2a55" : "#a9d8f2"} />
        {nacht ? (
          <g fill="#fff6c9">
            <circle cx="404" cy="82" r="20" /><circle cx="412" cy="76" r="18" fill="#1c2a55" />
            {[[220, 70], [262, 98], [300, 62], [342, 110], [236, 132], [430, 140]].map(([x, y]) => <circle key={x} cx={x} cy={y} r="2.2" />)}
          </g>
        ) : (
          <g>
            <circle cx="406" cy="84" r="22" fill="#ffd84a" />
            <path d="M214 98q4-18 22-14q10-14 24-2q16-2 16 16z" fill="#fff" />
            <path d="M306 70q3-12 15-9q8-10 17-1q11-1 11 10z" fill="#fff" />
          </g>
        )}
        <path d="M188 214q60-26 130-12t134-10v60H188z" fill={nacht ? "#1f3f3a" : "#6fb36b"} />
        <g fill={nacht ? "#141d3d" : "#c97b58"}>
          <rect x="226" y="164" width="92" height="52" /><path d="M218 166l54-26l54 26z" fill={nacht ? "#0f1630" : "#8e4632"} />
          {[238, 262, 286].map((x) => <rect key={x} x={x} y="178" width="14" height="14" fill={nacht ? "#ffd84a" : "#eaf6fd"} />)}
        </g>
        <path d="M320 40v212M188 146h264" stroke="#fff" strokeWidth="8" />
      </g>

      {/* Regal und Pflanze */}
      <g>
        <rect x="24" y="176" width="126" height="9" fill="#a9794a" />
        {[["#2f6fbf", 58, 18], ["#d4402f", 66, 14], ["#f2bd2b", 52, 20], ["#2e9e5b", 62, 15], ["#7a55a8", 56, 17]].reduce<{ x: number; teile: JSX.Element[] }>(
          (a, [f, h, b]) => ({
            x: a.x + (b as number) + 2,
            teile: [...a.teile, <rect key={a.x} x={a.x} y={176 - (h as number)} width={b as number} height={h as number} fill={f as string} />],
          }), { x: 34, teile: [] }).teile}
        <path d="M548 264h52l-7 44h-38z" fill="#c96f4a" />
        <path d="M574 264q-34-20-30-66q30 14 30 66q-4-52 22-84q18 40-22 84q8-34 42-40q-4 32-42 40" fill="#3f8f57" />
      </g>

      {/* Fensterbrett, Napf, Wollknäuel */}
      <rect x="96" y="302" width="448" height="18" rx="4" fill="#fff" /><rect x="96" y="314" width="448" height="6" fill="#b9c8d1" />
      <g>
        <path d="M424 284h70l-9 20h-52z" fill="#2f6fbf" />
        <ellipse cx="459" cy="284" rx="35" ry="7" fill="#24568f" />
        <ellipse className="futter" cx="459" cy="282" rx="27" ry="6" fill="#9a5b32" />
      </g>
      <g className="knaeuel">
        <circle cx="166" cy="286" r="17" fill="#d4402f" />
        <path d="M152 280q14-10 27-1M150 288q16-10 32-1M155 296q12-7 24-1M166 303q24 6 44-2" fill="none" stroke="#9c2a1d" strokeWidth="2" />
      </g>

      {/* Katze: sitzt, oder rollt sich zum Schlafen ein */}
      <g transform={`translate(320 303) scale(${GROESSE[phase] ?? 1})`}>
        {schlaeft ? (
          <g className="atmen">
            <ellipse cy="-36" rx="86" ry="37" fill={farbe} />
            <path d="M-20-71q40-10 78 14q-24 20-52 12z" fill={fleck} />
            <path d="M76-24q22 26-30 24h-70q-30 0-22-15q8-8 28-4h52q26 0 28-12z" fill={schatten} />
            <g transform="translate(-54 -40)"><Kopf farbe={farbe} schatten={schatten} fleck={fleck} fell={fell} zu gesund={gesund} muerrisch={false} /></g>
          </g>
        ) : (
          <g>
            <path className="schwanz" d="M52-14q56-2 48-58q-2-16-14-12q-9 4-5 18q6 26-34 28z" fill={schatten} />
            <g className="atmen">
              <path d="M-52 0q-14-86 24-122h56q38 36 24 122z" fill={farbe} />
              <path d="M10-120h20q30 30 25 80q-34-12-45-80z" fill={fleck} />
              <path d="M-20-2q-6-56 20-72q26 16 20 72z" fill={fell === "weiss" || fell === "dreifarbig" ? "#fff" : "#ffffff40"} />
            </g>
            <ellipse cx="-26" cy="-5" rx="21" ry="10" fill={farbe} stroke={schatten} strokeWidth="2.5" />
            <ellipse className="pfote" cx="26" cy="-5" rx="21" ry="10" fill={farbe} stroke={schatten} strokeWidth="2.5" />
            <g className="kopf"><g transform="translate(0 -142)"><Kopf farbe={farbe} schatten={schatten} fleck={fleck} fell={fell} zu={zu} gesund={gesund} muerrisch={muerrisch} /></g></g>
          </g>
        )}
        {schlaeft && <g className="zzz" fill={nacht ? "#fff6c9" : "#1f3a7a"} stroke={nacht ? "#1c2a55" : "#fff"} strokeWidth="4" paintOrder="stroke" fontFamily="Patrick Hand" fontSize="30"><text x="-6" y="-96">z</text><text x="16" y="-116" fontSize="38">z</text><text x="44" y="-142" fontSize="46">Z</text></g>}
        {aktion === "kuscheln" && <g className="herzen" fill="#d4402f">
          {[[-86, -150, 1], [78, -170, 1.3], [104, -110, 0.8]].map(([x, y, s]) => (
            <path key={x} transform={`translate(${x} ${y}) scale(${s})`} d="M0 8q-16-10-12-20q6-9 12 0q6-9 12 0q4 10-12 20z" />))}
        </g>}
      </g>
    </svg>
  );
}

function Kopf({ farbe, schatten, fleck, fell, zu, gesund, muerrisch }: {
  farbe: string; schatten: string; fleck: string; fell: Fell; zu: boolean; gesund: boolean; muerrisch: boolean;
}) {
  const strich = fell === "schwarz" ? "#c9ccd6" : "#33363f";
  return (
    <g>
      <path d="M-48-14l-6-50l36 20zM48-14l6-50l-36 20z" fill={farbe} />
      <path d="M-46-28l-3-24l18 11zM46-28l3-24l-18 11z" fill="#eba9a4" />
      <ellipse rx="56" ry="46" fill={farbe} />
      {fell === "dreifarbig" && <path d="M-55-8q2-34 40-38q8 26-14 42q-14 8-26-4z" fill={schatten} />}
      {(fell === "dreifarbig") && <path d="M14-45q36 6 41 36q-26 6-36-10z" fill={fleck} />}
      {(fell === "grau" || fell === "rot") && <path d="M-14-43l4 17M0-46v19M14-43l-4 17" stroke={schatten} strokeWidth="5" strokeLinecap="round" />}
      {zu ? (
        <path d="M-33-2q11 10 22 0M11-2q11 10 22 0" fill="none" stroke={strich} strokeWidth="4" strokeLinecap="round" />
      ) : (
        <g className="augen">
          <ellipse cx="-22" cy="-3" rx="11" ry={gesund ? 13 : 8} fill="#d9e86a" stroke="#33363f" strokeWidth="2" /><ellipse cx="22" cy="-3" rx="11" ry={gesund ? 13 : 8} fill="#d9e86a" stroke="#33363f" strokeWidth="2" />
          <ellipse cx="-22" cy="-3" rx="4.5" ry={gesund ? 10 : 6} fill="#1b1d24" /><ellipse cx="22" cy="-3" rx="4.5" ry={gesund ? 10 : 6} fill="#1b1d24" />
          <circle cx="-19" cy="-8" r="2.6" fill="#fff" /><circle cx="25" cy="-8" r="2.6" fill="#fff" />
        </g>
      )}
      {muerrisch && !zu && <path d="M-36-22l24 8M36-22l-24 8" stroke={strich} strokeWidth="5" strokeLinecap="round" />}
      <path d="M-6 12h12l-6 7z" fill="#e2807a" />
      <path d={muerrisch || !gesund ? "M-10 28q10-8 20 0" : "M0 19q-2 9-12 7M0 19q2 9 12 7"} fill="none" stroke={strich} strokeWidth="3" strokeLinecap="round" />
      <path d="M-34 14l-32-5M-34 20l-31 5M34 14l32-5M34 20l31 5" stroke={strich} strokeWidth="1.8" strokeLinecap="round" />
      {!gesund && <g><path d="M6 27l36 14" stroke="#fff" strokeWidth="8" strokeLinecap="round" /><path d="M8 28l18 7" stroke="#d4402f" strokeWidth="3" strokeLinecap="round" /><path d="M-40-30q40-18 80 0v-14q-40-16-80 0z" fill="#bfe3f5" /></g>}
    </g>
  );
}
