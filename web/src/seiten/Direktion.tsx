import { useZimmer } from "../kontext";
import { Feld, Formular, Heft, Knopf } from "../teile";

export function Direktion() {
  const { stand, tu } = useZimmer();
  const { worte, vorschlaege, rollen } = stand.moderation!;
  return (
    <Heft titel="Direktion">
      <p>Nur für Administrator:innen. Verwarnen und stummschalten geht weiter mit den Befehlen im Chat.</p>
      <h2>Vorgeschlagene Wörter</h2>
      {vorschlaege.length === 0 && <p className="leer">Es gibt keine offenen Vorschläge.</p>}
      <ul className="aufgaben">{vorschlaege.map((w) => (
        <li key={w}><b>{w}</b><span className="knopfreihe"><Knopf tu={() => tu("wort_dazu", { wort: w })}>Verbieten</Knopf><Knopf className="leise" tu={() => tu("wort_weg", { wort: w })}>Verwerfen</Knopf></span></li>
      ))}</ul>
      <h2>Verbotene Wörter</h2>
      <p>Nachrichten mit einem dieser Wörter löscht Gaia. Gezählt wird nur das ganze Wort.</p>
      <ul className="aufgaben">{worte.map((w) => <li key={w}><b>{w}</b><Knopf className="leise" tu={() => tu("wort_weg", { wort: w })}>Erlauben</Knopf></li>)}</ul>
      <Formular aktion="wort_dazu" knopf="Verbieten" werte={(f) => Object.fromEntries(f)}>
        <Feld text="Neues Wort"><input name="wort" required maxLength={50} /></Feld>
      </Formular>
      <h2>Rollen am Server</h2>
      <p>Diese Rollen vergibt Gaia. Heißt eine bei euch anders, wähl sie hier aus. Im Chat schickt dir <b>/rollenscan</b> alles mit Rechten als Datei.</p>
      <div className="tabelle"><table className="zeugnis rollen">
        <thead><tr><th>Gaia nennt sie</th><th>Am Server</th></tr></thead>
        <tbody>{rollen.braucht.map((r) => (
          <tr key={r.name}>
            <th>{r.name}<small>{r.zweck}</small></th>
            <td>
              <select aria-label={`Rolle für ${r.name}`} value={r.rolle ?? ""} onChange={(e) => void tu("rolle_zuordnen", { name: r.name, rolle: e.target.value })}>
                <option value="">{r.zugeordnet ? "Zuordnung aufheben" : r.rolle ? "Nach dem Namen" : "Fehlt noch"}</option>
                {rollen.server.map((s) => <option key={s.id} value={s.id} disabled={s.problem !== null && s.id !== r.rolle}>{s.name}{s.problem ? ` (${s.problem})` : ""}</option>)}
              </select>
              {r.problem && <small className="schlecht">Geht so nicht: {r.problem}.</small>}
              {r.vorschlag && <Knopf className="leise" tu={() => tu("rolle_zuordnen", { name: r.name, rolle: r.vorschlag!.id })}>„{r.vorschlag.name}“ nehmen</Knopf>}
            </td>
          </tr>
        ))}</tbody>
      </table></div>
    </Heft>
  );
}
