import { useEffect, useState } from "react";
import { datum, stunden, uhrwerk, useUhr, useZimmer } from "../kontext";
import { Feld, Formular, Heft, Knopf, Person, Rangliste, Umschalter } from "../teile";
import type { Treffen, Zeitraum, Zusage } from "../typen";

const TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"];

export function Lernen() {
  const { stand } = useZimmer();
  const l = stand.lernen;
  const [zeitraum, setZeitraum] = useState<Zeitraum>("woche");
  const meiste = Math.max(60, ...l.tage);
  return (
    <Heft titel="Lernen" rand={
      <section>
        <h2>Wer lernt am meisten?</h2>
        <Umschalter name="Zeitraum" wert={zeitraum} setze={setZeitraum} werte={[["woche", "Woche"], ["monat", "Monat"], ["alltime", "Immer"]]} />
        <Rangliste werte={stand.ranglisten[zeitraum].lernzeit} einheit={stunden} leer="In diesem Zeitraum hat noch niemand Lernzeit gesammelt." />
      </section>
    }>
      {l.fokus ? <Fokus /> : <FokusStart />}
      {l.andere.length > 0 && (
        <p className="mitlernende">{l.andere.map((a) => <Person key={a.uid} uid={a.uid}>{a.fach || "Fokuszeit"} bis {datum(a.ende, "zeit")}</Person>)}</p>
      )}
      <h2>Deine Woche: {stunden(l.tage.reduce((a, b) => a + b, 0))}</h2>
      <div className="woche">
        {l.tage.map((m, i) => (
          <div key={i} className={i === l.heute ? "heute-tag" : ""}>
            <span className="wert">{m ? stunden(m) : ""}</span>
            <span className="saeule" style={{ height: `${(m / meiste) * 100}%` }} />
            <span>{TAGE[i]}</span>
          </div>
        ))}
      </div>
      <h2>Lerntreffen</h2>
      {stand.treffen.length === 0 && <p className="leer">Gerade ist keines geplant. Setz eines an, die Ankündigung mit Knöpfen zum Zusagen kommt automatisch in den Chat.</p>}
      {stand.treffen.map((t) => <Termin key={t.nr} t={t} />)}
      <details>
        <summary>Neues Lerntreffen</summary>
        <Formular aktion="treffen_neu" knopf="Treffen ansetzen" werte={(f) => Object.fromEntries(f)}>
          <Feld text="Thema"><input name="titel" required maxLength={80} placeholder="Stöchiometrie üben" /></Feld>
          <div className="nebeneinander">
            <Feld text="Wann (Wiener Zeit)"><input name="wann" type="datetime-local" required /></Feld>
            <Feld text="Wo"><input name="ort" maxLength={60} placeholder="Sprachkanal Chemie" /></Feld>
          </div>
        </Formular>
      </details>
    </Heft>
  );
}

function FokusStart() {
  const { stand: { lernen: l }, tu } = useZimmer();
  const [minuten, setMinuten] = useState(25);
  const [fach, setFach] = useState("");
  return (
    <section className="fokus">
      <h2>Fokuszeit</h2>
      <p>Stell die Uhr und leg los. Ab {l.bonus_ab} vollen Minuten gibt es {l.bonus_coins} Coins extra. Zu zweit im Sprachkanal zählt die Zeit auch ohne Uhr.</p>
      <Umschalter name="Dauer" wert={String(minuten)} setze={(m) => setMinuten(Number(m))} werte={[15, 25, 45, 60, 90].map((m) => [String(m), `${m} min`])} />
      <Feld text="Woran arbeitest du?"><input value={fach} maxLength={30} onChange={(e) => setFach(e.target.value)} placeholder="Physik" /></Feld>
      <Knopf className="gross" tu={() => tu("fokus_start", { minuten, fach })}>Fokuszeit starten</Knopf>
    </section>
  );
}

function Fokus() {
  const { stand: { lernen: { fokus } }, tu } = useZimmer();
  const jetzt = useUhr();
  const ende = new Date(fokus!.ende).getTime();
  const rest = ende - jetzt;
  const um = rest <= 0;
  useEffect(() => { if (um) void tu("fokus_stopp"); }, [um, tu]);
  const anteil = Math.max(0, Math.min(1, rest / (fokus!.minuten * 60000)));
  const winkel = anteil * 2 * Math.PI;
  return (
    <section className="fokus laeuft">
      <svg viewBox="-54 -54 108 108" className="uhr" aria-hidden>
        <circle r="50" fill="#fff" stroke="#1f3a7a" strokeWidth="4" />
        {anteil > 0.999 ? <circle r="42" fill="#d4402f" />
          : <path d={`M0 0V-42A42 42 0 ${anteil > 0.5 ? 1 : 0} 1 ${42 * Math.sin(winkel)} ${-42 * Math.cos(winkel)}Z`} fill="#d4402f" />}
        {Array.from({ length: 12 }, (_, i) => <path key={i} d="M0-48v6" transform={`rotate(${i * 30})`} stroke="#1f3a7a" strokeWidth="2.5" />)}
      </svg>
      <div>
        <p className="restzeit" role="timer">{uhrwerk(rest)}</p>
        <p>{fokus!.fach || "Fokuszeit"} bis {datum(ende, "zeit")} Uhr. Du kannst das Fenster schließen, die Uhr läuft weiter.</p>
        <Knopf className="leise" tu={() => tu("fokus_stopp")}>Früher aufhören</Knopf>
      </div>
    </section>
  );
}

function Termin({ t }: { t: Treffen }) {
  const { stand: { ich }, tu, name } = useZimmer();
  const meine = t.antworten[ich.uid];
  const wer = (z: Zusage) => Object.keys(t.antworten).filter((u) => t.antworten[u] === z);
  return (
    <article className="termin">
      <p className="wann"><b>{datum(t.beginn)}</b>{datum(t.beginn, "zeit")}</p>
      <div>
        <h3>{t.titel}</h3>
        <p>{t.ort && `${t.ort}, `}angesetzt von {name(t.von)}</p>
        <p className="gaeste">{wer("ja").map((u) => <Person key={u} uid={u} />)}{wer("vielleicht").map((u) => <Person key={u} uid={u}>vielleicht</Person>)}</p>
        <div className="knopfreihe">
          <div className="umschalter" role="group" aria-label="Deine Antwort">
            {([["ja", "Bin dabei"], ["vielleicht", "Vielleicht"], ["nein", "Kann nicht"]] as [Zusage, string][]).map(([z, text]) => (
              <button key={z} type="button" aria-pressed={z === meine} onClick={() => tu("treffen_zusage", { nr: t.nr, antwort: z })}>{text}</button>
            ))}
          </div>
          {(t.von === ich.uid || ich.mod) && <Zweimal text="Absagen" sicher="Wirklich absagen?" tu={() => tu("treffen_absagen", { nr: t.nr })} />}
        </div>
      </div>
    </article>
  );
}

/** Fragt vor dem Löschen im Knopf selbst nach. */
export function Zweimal({ text, sicher, tu }: { text: string; sicher: string; tu: () => unknown }) {
  const [frage, setFrage] = useState(false);
  useEffect(() => {
    if (!frage) return;
    const t = setTimeout(() => setFrage(false), 4000);
    return () => clearTimeout(t);
  }, [frage]);
  return <Knopf className={frage ? "rot" : "leise"} tu={async () => { if (frage) await tu(); setFrage(!frage); }}>{frage ? sicher : text}</Knopf>;
}
