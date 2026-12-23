import { useState } from "react";
import { useZimmer } from "../kontext";
import { Heft, Knopf, Person } from "../teile";
import type { Frage } from "../typen";

export function Quiz() {
  const { stand: { quiz, ich }, tu } = useZimmer();
  const [fach, setFach] = useState("");
  const [frage, setFrage] = useState<Frage | null>(null);
  const [ergebnis, setErgebnis] = useState<{ gewaehlt: number; loesung: number } | null>(null);
  const [laeuft, setLaeuft] = useState(false);

  async function neu(welches = fach) {
    const a = await tu("quiz_frage", { fach: welches });
    if (a?.frage) {
      setFrage(a.frage);
      setErgebnis(null);
    }
  }
  async function antworte(nummer: number) {
    setLaeuft(true);
    const a = await tu("quiz_antwort", { nummer });
    setLaeuft(false);
    if (a) setErgebnis({ gewaehlt: nummer, loesung: a.loesung! });
    else setFrage(null);
  }

  return (
    <Heft titel="Fachquiz" rand={
      <section>
        <h2>Rangliste</h2>
        {quiz.rang.length === 0 && <p className="leer">Noch hat niemand geantwortet. Die erste richtige Antwort steht ganz oben.</p>}
        <ol className="rang">{quiz.rang.map((r) => (
          <li key={r.uid} className={r.uid === ich.uid ? "ich" : ""}><Person uid={r.uid}>{Math.round((r.richtig / r.versuche) * 100)} % richtig</Person><b>{r.richtig}</b></li>
        ))}</ol>
      </section>
    }>
      <p>Die erste richtige Antwort des Tages bringt {quiz.xp} XP und {quiz.coins} Coins. Je Frage hast du einen Versuch.</p>
      <div className="faecher" role="group" aria-label="Fach">
        {["", ...quiz.faecher].map((f) => (
          <button key={f} type="button" className="reiter" aria-pressed={f === fach} onClick={() => { setFach(f); void neu(f); }}>{f || "Gemischt"}</button>
        ))}
      </div>
      {!frage ? <Knopf className="gross" tu={() => neu()}>Erste Frage</Knopf> : (
        <section className="frage" aria-live="polite">
          <p className="fachname">{frage.fach}</p>
          <h2>{frage.frage}</h2>
          <ol>
            {frage.antworten.map((a, i) => {
              const nr = i + 1;
              const art = !ergebnis ? "" : nr === ergebnis.loesung ? "richtig" : nr === ergebnis.gewaehlt ? "falsch" : "";
              return <li key={nr}><button className={art} disabled={!!ergebnis || laeuft} onClick={() => antworte(nr)}>{a}
                {art === "richtig" && <span className="haken" aria-label="richtig">✓</span>}{art === "falsch" && <span className="haken" aria-label="falsch">f</span>}</button></li>;
            })}
          </ol>
          {ergebnis && <Knopf className="gross" tu={() => neu()}>Nächste Frage</Knopf>}
        </section>
      )}
    </Heft>
  );
}
