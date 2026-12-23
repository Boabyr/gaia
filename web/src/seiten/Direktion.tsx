import { useZimmer } from "../kontext";
import { Feld, Formular, Heft, Knopf } from "../teile";

export function Direktion() {
  const { stand, tu } = useZimmer();
  const { worte, vorschlaege } = stand.moderation!;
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
    </Heft>
  );
}
