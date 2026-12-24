import { stunden, useZimmer } from "../kontext";
import { Heft, Person } from "../teile";

const MONATE = ["Jänner", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];

export function Rueckblick() {
  const { stand: { rueckblick: r } } = useZimmer();
  const zahl = (art: string, n: number) => (art === "lernminuten" ? stunden(n) : n.toLocaleString("de-AT"));
  const bereiche = r.bereiche.filter((b) => b.alle > 0);
  const meiste = Math.max(1, ...r.monate.map((m) => m.lernminuten));
  return (
    <Heft titel={`Schuljahr ${r.schuljahr}`} rand={bereiche.length > 0 &&
      <section>
        <h2>Fleißbildchen</h2>
        {bereiche.map((b) => (
          <div key={b.art} className="fleiss"><p>{b.art === "lernminuten" ? "Lernzeit" : b.text}</p>
            <ol>{b.beste.map(([uid, n]) => <li key={uid}><Person uid={uid}>{zahl(b.art, n)}</Person></li>)}</ol></div>
        ))}
      </section>
    }>
      {bereiche.length === 0 ? <p className="leer">Dieses Schuljahr ist noch ein leeres Heft. Ab jetzt zählt mit, was ihr gemeinsam macht, und hier steht es am Ende.</p> : <>
        <p>Das haben wir seit September gemeinsam geschafft. Daneben steht dein Anteil.</p>
        <table className="zeugnis">
          <thead><tr><th scope="col">Gegenstand</th><th scope="col">Alle</th><th scope="col">Du</th></tr></thead>
          <tbody>{bereiche.map((b) => <tr key={b.art}><th scope="row">{b.art === "lernminuten" ? "Lernzeit" : b.text}</th><td>{zahl(b.art, b.alle)}</td><td className="note">{zahl(b.art, b.ich)}</td></tr>)}</tbody>
        </table>
        <h2>Monat für Monat</h2>
        <table className="monate"><thead><tr><th scope="col">Monat</th><th scope="col">Lernzeit</th><th scope="col">Nachrichten</th></tr></thead>
          <tbody>{r.monate.map((m) => (
            <tr key={m.monat}><th scope="row">{MONATE[Number(m.monat.slice(5)) - 1]}</th>
              <td><span className="strich" style={{ width: `${(m.lernminuten / meiste) * 60}%` }} />{stunden(m.lernminuten)}</td><td>{m.nachrichten.toLocaleString("de-AT")}</td></tr>
          ))}</tbody></table>
        <p className="leer">Gezählt werden nur Mengen, nie Inhalte.</p>
      </>}
    </Heft>
  );
}
