import { useState } from "react";
import { useZimmer } from "../kontext";
import { Bild, Knopf } from "../teile";
import type { Fachfarbe, LetzteStundeSicht } from "../typen";
import { FACH, Karte, Rueckseite, kartenname } from "./Karte";
import { Verlauf } from "./Verlauf";

export function LetzteStunde({ s }: { s: LetzteStundeSicht }) {
  const { stand: { ich }, tu, name } = useZimmer();
  const [wahl, setWahl] = useState<string | null>(null);   // freie Karte, die auf ein Fach wartet
  const [ansage, setAnsage] = useState(false);
  const dran = s.dran === ich.uid;
  const zug = async (art: string, mehr: object = {}) => {
    setWahl(null);
    if (await tu("spielzug", { art, ...mehr })) setAnsage(false);
  };
  const lege = (karte: string) => (karte.includes("-") ? zug("legen", { karte, ansage }) : setWahl(karte));
  // Die anderen in Sitzreihenfolge, angefangen nach mir
  const platz = s.leute.indexOf(ich.uid);
  const andere = platz < 0 ? s.leute : [...s.leute.slice(platz + 1), ...s.leute.slice(0, platz)];
  const waehlend = dran && wahl && s.hand.includes(wahl) ? wahl : null;

  return (
    <>
      <ul className="gegner">
        {andere.map((u) => (
          <li key={u} data-dran={s.dran === u}>
            <Bild uid={u} /><span>{name(u)}</span>
            <span className="rueckseiten" aria-label={`${s.karten[u]} Karten`}>{Array.from({ length: Math.min(8, s.karten[u]) }, (_, i) => <Rueckseite key={i} />)}<b>{s.karten[u]}</b></span>
          </li>
        ))}
      </ul>
      <div className="mitte">
        <button className="stapel" disabled={!dran || !!s.gezogen} onClick={() => zug("ziehen")}><Rueckseite /><span>{dran && !s.gezogen ? "Karte ziehen" : `${s.stapel} im Stapel`}</span></button>
        <div className="ablage" key={s.gelegt}><Karte karte={s.oben} wunsch={s.fach} /></div>
        <div className="lage">
          <p className="gefragt" style={{ background: FACH[s.fach].farbe }}>{FACH[s.fach].name}</p>
          <p>{s.sieger ? "Schulschluss" : dran ? <b>Du bist dran</b> : `${name(s.dran!)} ist dran`}</p>
          {s.leute.length > 2 && <p className="richtung">{s.richtung === 1 ? "↻ im Uhrzeigersinn" : "↺ gegen den Uhrzeigersinn"}</p>}
          {dran && s.rest <= 15 && <p className="eilig" role="timer">Noch {s.rest} Sekunden</p>}
        </div>
        <Verlauf zeilen={s.verlauf} />
      </div>
      {!s.sieger && <div className="knopfreihe rufe">
        {s.vergessen === ich.uid && <Knopf className="rot gross" tu={() => zug("ansage")}>Letzte Stunde!</Knopf>}
        {s.vergessen && s.vergessen !== ich.uid && platz >= 0 && <Knopf className="rot gross" tu={() => zug("erwischt")}>{name(s.vergessen)} erwischen</Knopf>}
        {dran && s.hand.length === 2 && <button type="button" className="knopf ansage" aria-pressed={ansage} onClick={() => setAnsage(!ansage)}>„Letzte Stunde!“ ansagen</button>}
        {dran && s.gezogen && <Knopf className="leise" tu={() => zug("behalten")}>{kartenname(s.gezogen)} behalten</Knopf>}
      </div>}
      {waehlend && (
        <div className="fachwahl" role="group" aria-label="Fach wünschen"><span>Welches Fach kommt dran?</span>
          {(Object.keys(FACH) as Fachfarbe[]).map((f) => <button key={f} style={{ background: FACH[f].farbe }} onClick={() => zug("legen", { karte: waehlend, fach: f, ansage })}>{FACH[f].name}</button>)}
          <button className="knopf leise" onClick={() => setWahl(null)}>Doch nicht</button>
        </div>
      )}
      {platz >= 0 && <div className="hand" role="group" aria-label="Deine Karten">
        {s.hand.map((k, i) => {
          const geht = s.spielbar.includes(k);
          return <button key={`${k}${i}`} disabled={!geht} data-wahl={k === waehlend} onClick={() => lege(k)}><Karte karte={k} /></button>;
        })}
      </div>}
    </>
  );
}
