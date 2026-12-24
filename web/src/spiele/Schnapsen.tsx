import { useState, type CSSProperties } from "react";
import { useZimmer } from "../kontext";
import { Bild, Knopf } from "../teile";
import type { SchnapsSicht } from "../typen";
import { Rueckseite } from "./Karte";
import { FARBE, Farbzeichen, Schnapskarte, schnapsname } from "./Schnapskarte";
import { Verlauf } from "./Verlauf";

const FRAGE: Record<string, string> = { trumpf: "Welche Farbe soll Trumpf sein?", ansage: "Was sagst du an?", talon: "Du spielst. Willst du den Talon?" };

/** Tisch für Schnapsen, Dreierschnapsen und Bauernschnapsen. */
export function Schnapsen({ s }: { s: SchnapsSicht }) {
  const { stand: { ich }, tu, name } = useZimmer();
  const [weg, setWeg] = useState<string[]>([]);       // zwei Karten für den Talon
  const dran = s.dran === ich.uid;
  const platz = s.leute.indexOf(ich.uid);
  const andere = platz < 0 ? s.leute : [...s.leute.slice(platz + 1), ...s.leute.slice(0, platz)];
  const zug = (d: object) => tu("spielzug", d);
  const gewaehlt = weg.filter((k) => s.hand.includes(k));
  const waehle = (k: string) => setWeg(gewaehlt.includes(k) ? gewaehlt.filter((x) => x !== k) : [...gewaehlt, k].slice(-2));
  const pause = s.phase === "abrechnung";
  // Der letzte Stich bleibt liegen, bis die nächste Karte fällt
  const alt = s.stich.length === 0 && s.letzter;
  const liegt = alt ? alt.karten : s.stich;
  const rolle = (u: string) => [
    s.partner === u && "Partner", s.spieler === u && s.ansage !== "Normales Spiel" && s.ansage,
    s.spieler === u && s.leute.length === 3 && s.ansage === "Normales Spiel" && "spielt allein",
    s.setzt_aus === u && "setzt aus", s.zugedreht === u && "hat zugedreht", s.gebote?.[u],
  ].filter(Boolean).join(", ");
  const stiche = (n: number) => (n === 1 ? "1 Stich" : `${n} Stiche`);

  return (
    <>
      <ul className="gegner">
        {andere.map((u) => (
          <li key={u} data-dran={s.dran === u}>
            <Bild uid={u} /><span>{name(u)}<small>{[rolle(u), stiche(s.stiche[u])].filter(Boolean).join(", ")}</small></span>
            <b className="punktestand" title={`${s.punkte[u]} von ${s.ziel} Punkten`}>{s.punkte[u]}</b>
          </li>
        ))}
      </ul>
      <div className="mitte">
        <div className="talon" aria-label={s.talon ? `Talon mit ${s.talon} Karten` : undefined}>
          {s.offen && <div className="offen"><Schnapskarte karte={s.offen} /></div>}
          {s.talon > (s.offen ? 1 : 0) && <div className="deck"><Rueckseite text="Schnapsen" /></div>}
        </div>
        <ul className="stich" data-alt={!!alt}>
          {liegt.map(([u, k]) => <li key={k} data-sieger={!!alt && alt.sieger === u}><Schnapskarte karte={k} /><small>{u === ich.uid ? "Du" : name(u).split(" ")[0]}</small></li>)}
        </ul>
        <div className="lage">
          <p className="trumpf">{s.trumpf ? <><Farbzeichen farbe={s.trumpf} />{FARBE[s.trumpf]} ist Trumpf</> : s.phase === "trumpf" ? "Noch kein Trumpf" : "Ohne Trumpf"}</p>
          {s.spieler && s.leute.length > 2 && <p>{s.ansage}{s.kontra && `, ${s.kontra}`}</p>}
          {!pause && <p>{dran ? <b>Du bist dran</b> : s.dran && `${name(s.dran)} ist dran`}</p>}
          {s.augen !== null && <p>{s.partner ? "Ihr habt" : "Du hast"} <b>{s.augen} Augen</b>, {stiche(s.stiche[ich.uid] + (s.partner ? s.stiche[s.partner] : 0))}</p>}
          {platz >= 0 && <p>Bummerl: <b>{s.punkte[ich.uid]}</b> von {s.ziel}</p>}
          {dran && s.rest <= 15 && <p className="eilig" role="timer">Noch {s.rest} Sekunden</p>}
        </div>
        <Verlauf zeilen={s.verlauf} />
      </div>
      {pause && s.ergebnis && !s.sieger && (
        <div className="abrechnung">
          <p><b>{s.ergebnis.grund}.</b> {s.ergebnis.sieger.map((u) => (u === ich.uid ? "Du" : name(u))).join(" und ")}: +{s.ergebnis.wert}</p>
          {platz >= 0 && (s.bereit.includes(ich.uid) ? <span>Warte auf die anderen.</span> : <Knopf tu={() => zug({ art: "weiter" })}>Nächstes Blatt</Knopf>)}
        </div>
      )}
      {!pause && (s.moeglich.length > 0 || s.druecken) && (
        <div className="ansagen" role="group" aria-label={FRAGE[s.phase] ?? "Ansagen"}>
          {dran && FRAGE[s.phase] && <p>{s.druecken ? "Leg zwei Karten weg. Sie zählen für niemanden." : FRAGE[s.phase]}</p>}
          {s.moeglich.map(({ text, erklaert, ...d }) => (
            <Knopf key={text} className={d.art === "kontra" ? "rot" : d.was === "" ? "leise" : ""} tu={() => zug(d)}>
              {d.art === "trumpf" && d.farbe && <Farbzeichen farbe={d.farbe} />}<span>{text}{erklaert && <small>{erklaert}</small>}</span>
            </Knopf>
          ))}
          {s.druecken && <Knopf disabled={gewaehlt.length !== 2} tu={async () => { if (await zug({ art: "druecken", karten: gewaehlt })) setWeg([]); }}>Diese zwei weglegen</Knopf>}
        </div>
      )}
      {platz >= 0 && <div className="hand" role="group" aria-label="Deine Karten" style={{ "--n": Math.max(1, s.hand.length) } as CSSProperties}>
        {s.hand.map((k) => {
          const geht = s.spielbar.includes(k) || !!s.druecken;
          // Beim Reizen will man seine Karten sehen, also nur im Stich abdunkeln
          return <button key={k} disabled={!geht} data-ruhig={!dran || s.phase !== "spiel"} data-wahl={!!s.druecken && gewaehlt.includes(k)}
            aria-label={schnapsname(k)} onClick={() => (s.druecken ? waehle(k) : zug({ art: "legen", karte: k }))}><Schnapskarte karte={k} /></button>;
        })}
      </div>}
    </>
  );
}
