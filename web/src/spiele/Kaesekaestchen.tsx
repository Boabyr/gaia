import { useZimmer } from "../kontext";
import { Person } from "../teile";
import type { KaeseSicht } from "../typen";

const FARBEN = ["#1f3a7a", "#c22e1e", "#17693b", "#7a3fa0"];
const G = 60;     // Kantenlänge eines Kästchens

export function Kaesekaestchen({ s }: { s: KaeseSicht }) {
  const { stand: { ich }, tu, name } = useZimmer();
  const dran = s.dran === ich.uid;
  const farbe = (u: string) => FARBEN[s.leute.indexOf(u) % FARBEN.length] ?? "#777";
  const n = s.seite;
  const striche = [
    ...Array.from({ length: (n + 1) * n }, (_, i) => ({ art: "h", z: Math.floor(i / n), s: i % n })),
    ...Array.from({ length: n * (n + 1) }, (_, i) => ({ art: "v", z: Math.floor(i / (n + 1)), s: i % (n + 1) })),
  ];
  return (
    <div className="kaese">
      <svg viewBox={`-20 -20 ${n * G + 40} ${n * G + 40}`} role="group" aria-label="Spielfeld">
        <g stroke="#cfe0ee">{Array.from({ length: (n * G + 40) / 15 + 1 }, (_, i) => <path key={i} d={`M${i * 15 - 15}-20V${n * G + 20}M-20 ${i * 15 - 15}H${n * G + 20}`} />)}</g>
        {Object.entries(s.felder).map(([f, u]) => {
          const [z, sp] = f.split("-").map(Number);
          return <g key={f} className="feld-neu"><rect x={sp * G} y={z * G} width={G} height={G} fill={farbe(u)} opacity=".18" />
            <text x={sp * G + G / 2} y={z * G + G / 2 + 11} textAnchor="middle" fontFamily="Patrick Hand" fontSize="32" fill={farbe(u)}>{name(u).slice(0, 1)}</text></g>;
        })}
        {striche.map(({ art, z, s: sp }) => {
          const id = `${art}-${z}-${sp}`;
          const [x1, y1] = [sp * G, z * G];
          const [x2, y2] = art === "h" ? [x1 + G, y1] : [x1, y1 + G];
          const von = s.striche[id];
          if (von) return <line key={id} x1={x1} y1={y1} x2={x2} y2={y2} stroke={farbe(von)} strokeWidth={id === s.letzter ? 7 : 4.5} strokeLinecap="round" />;
          if (!dran) return null;
          const ziehe = () => tu("spielzug", { strich: id });
          return <g key={id} className="frei" role="button" tabIndex={0} aria-label={`${art === "h" ? "Waagrecht" : "Senkrecht"}, Reihe ${z + 1}, Spalte ${sp + 1}`} onClick={ziehe}
            onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); void ziehe(); } }}>
            <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="transparent" strokeWidth="26" /><line className="vorschau" x1={x1} y1={y1} x2={x2} y2={y2} stroke={farbe(ich.uid)} strokeWidth="5" strokeLinecap="round" /></g>;
        })}
        {Array.from({ length: (n + 1) ** 2 }, (_, i) => <circle key={i} cx={(i % (n + 1)) * G} cy={Math.floor(i / (n + 1)) * G} r="4.5" fill="#1f3a7a" />)}
      </svg>
      <div>
        <p className="ansagen">{s.sieger ? "Alle Kästchen sind zu." : dran ? <b>Du bist dran. Zieh einen Strich.</b> : `${name(s.dran!)} ist dran.`}{dran && s.rest <= 15 && <span className="eilig"> Noch {s.rest} Sekunden</span>}</p>
        <ul className="rang">{s.leute.map((u) => <li key={u} style={{ borderColor: farbe(u) }} className="farbrand"><Person uid={u} /><b>{s.punkte[u]}</b></li>)}</ul>
      </div>
    </div>
  );
}
