import { useState } from "react";
import { datum, stunden, useZimmer } from "../kontext";
import { Feld, Formular, Heft, Knopf, Person, Text } from "../teile";

export function Heute() {
  const { stand, tu, gehe, name } = useZimmer();
  const { wochenziel: w, ich, advent, katze, lernen, treffen, ereignisse, abwesend, spiele } = stand;
  const weg = abwesend.filter((a) => a.weg && stand.namen[a.uid]);
  const naechste = treffen.slice(0, 3);
  const katzenName = katze.name || "Deine Katze";
  const hungrig = katze.gesund && !katze.schlaeft && katze.gefuettert < katze.futter_max;

  return (
    <div className="heute">
      <section className="tafel">
        <p className="kreide-datum">{datum(Date.now(), "lang")}</p>
        <h1>{w.text}</h1>
        <div className="kreide-balken" role="progressbar" aria-valuemin={0} aria-valuemax={w.ziel} aria-valuenow={Math.min(w.ist, w.ziel)} aria-label="Wochenziel">
          <span style={{ width: `${Math.min(100, (w.ist / w.ziel) * 100)}%` }} />
        </div>
        <p>
          {w.geschafft ? "Geschafft! " : `${w.ist} von ${w.ziel}, ${w.tage === 1 ? "heute ist der letzte Tag" : `noch ${w.tage} Tage`}. `}
          Dein Beitrag: {w.leute[ich.uid] ?? 0}.
          {!w.geschafft && ` Wer mithilft, bekommt am Ziel ${w.xp} XP und ${w.coins} Coins.`}
        </p>
        {ich.tagesbonus && <Knopf className="kreide" tu={() => tu("tagesbonus")}>Tagesbonus abholen</Knopf>}
      </section>

      <Heft titel="Was heute ansteht" rand={
        <>
          {weg.length > 0 && <section><h2>Nicht da</h2>{weg.map((a) => <Person key={a.uid} uid={a.uid}>bis {datum(a.bis)}{a.grund && `, ${a.grund}`}</Person>)}</section>}
          <section>
            <h2>Demnächst</h2>
            {ereignisse.length === 0 && <p className="leer">In den nächsten Wochen steht nichts im Kalender.</p>}
            <ul className="liste">
              {ereignisse.slice(0, 6).map((e) => (
                <li key={e.art + e.was}>
                  <b>{e.tage === 0 ? "Heute" : e.tage === 1 ? "Morgen" : datum(e.datum)}</b>{" "}
                  {e.art === "geburtstag" ? `Geburtstag von ${name(e.was)}` : e.was}
                </li>
              ))}
            </ul>
          </section>
        </>
      }>
        {advent && <Advent />}
        <ul className="aufgaben">
          {!katze.gesund && <li><span>{katzenName} ist krank und braucht den Tierarzt.</span><button className="knopf" onClick={() => gehe("katze")}>Zur Katze</button></li>}
          {hungrig && <li><span>{katzenName} hat Hunger ({katze.gefuettert} von {katze.futter_max} Portionen).</span><button className="knopf" onClick={() => gehe("katze")}>Zur Katze</button></li>}
          {spiele.tische.filter((t) => t.platz && !t.leute.includes(ich.uid)).map((t) => (
            <li key={t.nr}><span>{name(t.leute[0])} hat einen Tisch für {spiele.regeln[t.art].name} aufgemacht.</span>
              <Knopf tu={async () => { if (await tu("tisch_dazu", { nr: t.nr })) gehe("spiele"); }}>Mitspielen</Knopf></li>
          ))}
          {lernen.andere.map((a) => <li key={a.uid}><span><Person uid={a.uid}>lernt gerade{a.fach && ` ${a.fach}`} bis {datum(a.ende, "zeit")}</Person></span><button className="knopf" onClick={() => gehe("lernen")}>Mitlernen</button></li>)}
          {naechste.map((t) => (
            <li key={t.nr}><span><b>{t.titel}</b><small>{datum(t.beginn)}, {datum(t.beginn, "zeit")} Uhr{t.ort && `, ${t.ort}`}</small></span><button className="knopf" onClick={() => gehe("lernen")}>Zum Treffen</button></li>
          ))}
          <li><span>{lernen.tage[lernen.heute] ? `Du hast heute schon ${stunden(lernen.tage[lernen.heute])} gelernt.` : "Heute hast du noch keine Lernzeit."}</span><button className="knopf" onClick={() => gehe("lernen")}>Lernen</button></li>
        </ul>
        <h2>Umfrage im Chat starten</h2>
        <Umfrage />
      </Heft>
    </div>
  );
}

function Advent() {
  const { stand, tu } = useZimmer();
  const a = stand.advent!;
  return (
    <section className="advent">
      <span className="tuer" data-offen={a.offen}>{a.tag}</span>
      <div>
        <h2>Türchen {a.tag}</h2>
        {!a.offen && <Knopf tu={() => tu("tuerchen")}>Türchen öffnen</Knopf>}
        {a.text && <p><Text>{a.text}</Text></p>}
        {a.offen && a.quiz && !a.geloest && (
          <Formular aktion="advent_antwort" knopf="Antworten" werte={(f) => ({ text: f.get("text") })}>
            <Feld text="Deine Antwort"><input name="text" required maxLength={80} autoComplete="off" /></Feld>
          </Formular>
        )}
        {a.quiz && a.geloest && <p className="gut">Gelöst!</p>}
      </div>
    </section>
  );
}

function Umfrage() {
  const [anzahl, setAnzahl] = useState(2);
  return (
    <Formular aktion="umfrage" knopf="Umfrage posten" fertig={() => setAnzahl(2)}
      werte={(f) => ({ frage: f.get("frage"), optionen: f.getAll("option") })}>
      <Feld text="Frage"><input name="frage" required maxLength={200} placeholder="Welches Thema üben wir am Freitag?" /></Feld>
      <div className="nebeneinander">
        {Array.from({ length: anzahl }, (_, i) => (
          <Feld key={i} text={`Antwort ${i + 1}`}><input name="option" required={i < 2} maxLength={100} /></Feld>
        ))}
      </div>
      {anzahl < 10 && <button type="button" className="knopf leise" onClick={() => setAnzahl(anzahl + 1)}>Weitere Antwort</button>}
    </Formular>
  );
}
