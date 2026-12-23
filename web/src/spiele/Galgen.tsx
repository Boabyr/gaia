import { useEffect, useState } from "react";
import { useZimmer } from "../kontext";
import { Knopf } from "../teile";
import type { GalgenSicht } from "../typen";
import { Verlauf } from "./Verlauf";

const TASTEN = ["QWERTZUIOPÜ", "ASDFGHJKLÖÄ", "YXCVBNMß"];
/** Ein Strich je Fehler. */
const STRICHE = ["M20 226h110", "M50 226V26", "M50 26h104", "M50 66l40-40", "M154 26v28", "M154 54a20 20 0 1 0 .1 0", "M154 94v62", "M154 108l-28 26M154 108l28 26", "M154 156l-24 40M154 156l24 40"];

export function Galgen({ s }: { s: GalgenSicht }) {
  const { stand: { ich }, tu, name } = useZimmer();
  const [ganz, setGanz] = useState("");
  const darf = !s.sieger && s.leute.includes(ich.uid) && s.steller !== ich.uid;
  const rate = (tipp: string) => tu("spielzug", { tipp });

  useEffect(() => {
    if (!darf) return;
    const taste = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || (e.target as HTMLElement).matches("input, select, textarea")) return;
      const b = e.key === "ß" ? "ß" : e.key.toUpperCase();
      if (TASTEN.some((z) => b.length === 1 && z.includes(b)) && !s.geraten.includes(b)) void rate(b);
    };
    window.addEventListener("keydown", taste);
    return () => window.removeEventListener("keydown", taste);
  });

  return (
    <div className="tafel galgentafel">
      <svg viewBox="0 0 210 240" role="img" aria-label={`${s.fehlversuche.length} von ${s.max} Fehlern`}>
        {STRICHE.slice(0, s.fehlversuche.length).map((d) => <path key={d} d={d} pathLength={1} />)}
        {s.fehlversuche.length === 0 && <text x="105" y="124" textAnchor="middle">Noch kein Fehler</text>}
      </svg>
      <div>
        <p>{s.fach}{s.hinweis && `: ${s.hinweis}`}</p>
        {s.steller && <p>Das Wort kommt von {s.steller === ich.uid ? "dir" : name(s.steller)}.</p>}
        <p className="ratewort" aria-label={s.wort.map((c) => c ?? "Lücke").join(" ")}>
          {s.wort.map((c, i) => <span key={i} data-leer={c === " "} data-neu={!!s.sieger && !!c && c !== " " && c !== "-" && !s.geraten.includes(c)}>{c}</span>)}
        </p>
        {darf && <>
          <div className="tasten">{TASTEN.map((z) => <div key={z}>{[...z].map((b) => (
            <button key={b} disabled={s.geraten.includes(b)} data-falsch={s.fehlversuche.includes(b)} onClick={() => rate(b)}>{b}</button>
          ))}</div>)}</div>
          <form className="ganzes" onSubmit={async (e) => { e.preventDefault(); if (ganz.trim() && await rate(ganz)) setGanz(""); }}>
            <input value={ganz} onChange={(e) => setGanz(e.target.value)} maxLength={30} placeholder="Ganzes Wort" aria-label="Ganzes Wort raten" autoComplete="off" />
            <Knopf className="kreide" disabled={ganz.trim().length < 3} tu={async () => { if (await rate(ganz)) setGanz(""); }}>Lösen</Knopf>
          </form>
        </>}
        <Verlauf zeilen={s.verlauf} />
      </div>
    </div>
  );
}
