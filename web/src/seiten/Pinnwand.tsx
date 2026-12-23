import { oeffne } from "../discord";
import { datum, useZimmer } from "../kontext";
import { Feld, Formular, Person } from "../teile";
import { Zweimal } from "./Lernen";

export function Pinnwand() {
  const { stand: { sprueche, beitraege, ich, namen }, tu, name } = useZimmer();
  const leute = Object.entries(namen).filter(([uid]) => !uid.startsWith("pc")).sort((a, b) => a[1].localeCompare(b[1], "de"));
  return (
    <div className="kork">
      <h1>Pinnwand</h1>
      <section className="zettelwand">
        <div className="notiz neu">
          <h2>Spruch aufhängen</h2>
          <Formular aktion="spruch_neu" knopf="Aufhängen" werte={(f) => Object.fromEntries(f)}>
            <Feld text="Wer hat es gesagt?"><select name="uid" required defaultValue=""><option value="" disabled>Bitte wählen</option>{leute.map(([uid, n]) => <option key={uid} value={uid}>{n}</option>)}</select></Feld>
            <Feld text="Was wurde gesagt?"><textarea name="text" required maxLength={500} rows={3} /></Feld>
          </Formular>
        </div>
        {beitraege.map((b) => (
          <article key={b.nr} className="notiz beitrag">
            <p className="sterne">★ {b.sterne}</p>
            <blockquote>{b.text || "Ein Bild. Schau es dir im Chat an."}</blockquote>
            <Person uid={b.uid}>#{b.kanal}, {datum(b.datum)}</Person>
            <button className="knopf leise" onClick={() => oeffne(b.url)}>Zur Nachricht</button>
          </article>
        ))}
        {sprueche.map((s) => (
          <article key={s.nr} className={`notiz spruch farbe${s.nr % 3}`}>
            <blockquote>„{s.text}“</blockquote>
            <p className="wer">{name(s.uid)}, {s.datum}</p>
            {(ich.mod || ich.uid === s.uid || ich.uid === s.von) && <Zweimal text="Abnehmen" sicher="Wirklich abnehmen?" tu={() => tu("spruch_weg", { nr: s.nr })} />}
          </article>
        ))}
      </section>
      {sprueche.length + beitraege.length === 0 && <p className="hinweis">Hier hängt noch nichts. Nachrichten mit genug ⭐ im Chat landen von selbst auf der Pinnwand.</p>}
    </div>
  );
}
