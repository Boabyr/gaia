import { useEffect, useRef, useState } from "react";
import { useUhr, useZimmer } from "../kontext";
import { Balken, Rangliste } from "../teile";
import type { RechnenSicht } from "../typen";

export function Kopfrechnen({ s }: { s: RechnenSicht }) {
  const { stand: { ich }, tu } = useZimmer();
  const [wert, setWert] = useState("");
  const [rest, setRest] = useState(s.rest);
  const jetzt = useUhr(200);
  const geholt = useRef(0);
  const feld = useRef<HTMLInputElement>(null);
  const punkte = s.leute.map((u) => [u, s.punkte[u]] as [string, number]).sort((a, b) => b[1] - a[1]);

  // Zwischen zwei Antworten des Servers zählt die Uhr selbst weiter
  useEffect(() => { geholt.current = Date.now(); }, [s]);
  useEffect(() => { setRest(Math.max(0, s.vorlauf > 0 ? s.rest : s.rest - (jetzt - geholt.current) / 1000)); }, [jetzt, s]);
  useEffect(() => { feld.current?.focus(); }, [s.nummer, s.aufgabe === null]);

  if (s.sieger) return <div className="rechnen"><Rangliste werte={punkte} einheit={(n) => `${n} richtig`} leer="" /></div>;
  if (s.vorlauf > 0) return <div className="rechnen"><p className="aufgabe">{Math.ceil(s.vorlauf)}</p><p>Gleich geht es los.</p></div>;
  return (
    <div className="rechnen">
      <Balken ist={rest} ziel={s.dauer} text="Restzeit" />
      {s.aufgabe && <form onSubmit={(e) => {
        e.preventDefault();
        if (!wert.trim()) return;
        void tu("spielzug", { nummer: s.nummer, wert });
        setWert("");
      }}>
        <p className="aufgabe">{s.aufgabe} =</p>
        <input ref={feld} value={wert} onChange={(e) => setWert(e.target.value.replace(/\D/g, ""))} inputMode="numeric" autoComplete="off" maxLength={5} aria-label="Ergebnis" />
        <button className="knopf gross">Weiter</button>
      </form>}
      <p className={s.richtig === false ? "schlecht" : "gut"} aria-live="polite">{s.richtig === null ? "" : s.richtig ? "Stimmt!" : "Leider falsch."} {s.punkte[ich.uid] ?? 0} richtig</p>
      {s.leute.length > 1 && <Rangliste werte={punkte} einheit={(n) => String(n)} leer="" />}
    </div>
  );
}
