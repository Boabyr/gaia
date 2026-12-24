import { useEffect, useRef, useState } from "react";
import { schicke } from "../api";
import { useZimmer } from "../kontext";
import { Knopf, Rangliste } from "../teile";
import type { SlfSicht } from "../typen";

export function StadtLandFluss({ s }: { s: SlfSicht }) {
  const { stand: { ich } } = useZimmer();
  const dabei = s.leute.includes(ich.uid);
  const punkte = s.leute.map((u) => [u, s.punkte[u]] as [string, number]).sort((a, b) => b[1] - a[1]);
  return (
    <div className="slf">
      <div className="slfkopf">
        <span className="buchstabe" aria-label={`Buchstabe ${s.buchstabe}`}>{s.buchstabe}</span>
        <p><b>Runde {s.runde} von {s.runden}</b>{!s.sieger && <span role="timer" className={s.rest <= 10 ? "eilig" : ""}> noch {s.rest} Sekunden</span>}</p>
      </div>
      {s.phase === "schreiben" && !s.sieger ? (dabei ? <Schreiben key={s.runde} s={s} /> : <p>Alle schreiben gerade.</p>) : <Werten s={s} dabei={dabei} />}
      {s.runde > 1 || s.sieger ? <><h2>Punkte</h2><Rangliste werte={punkte} einheit={(n) => String(n)} leer="" /></> : null}
    </div>
  );
}

function Schreiben({ s }: { s: SlfSicht }) {
  const { stand: { ich }, tu, name } = useZimmer();
  const [werte, setWerte] = useState<string[]>(s.antworten[ich.uid] ?? s.spalten.map(() => ""));
  const neueste = useRef(werte);
  const erstes = useRef(true);
  neueste.current = werte;

  // Entwürfe laufend schicken: Bei „Stopp“ zählt, was schon dasteht
  useEffect(() => {
    if (erstes.current) { erstes.current = false; return; }
    const t = setTimeout(() => { schicke("spielzug", { art: "schreiben", antworten: neueste.current }).catch(() => {}); }, 350);
    return () => clearTimeout(t);
  }, [werte]);

  return (
    <form className="slfblatt" onSubmit={(e) => { e.preventDefault(); void tu("spielzug", { art: "stopp", antworten: werte }); }}>
      {s.spalten.map((spalte, i) => (
        <label key={spalte}><span>{spalte}</span>
          <input value={werte[i]} maxLength={40} autoFocus={i === 0} autoComplete="off" placeholder={`${s.buchstabe} …`} onChange={(e) => setWerte(werte.map((w, j) => (j === i ? e.target.value : w)))} /></label>
      ))}
      {s.gestoppt ? <p className="eilig">{s.gestoppt === ich.uid ? "Du hast" : `${name(s.gestoppt)} hat`} Stopp gerufen!</p>
        : <button className="knopf rot gross" disabled={werte.some((w) => !w.trim())}>Stopp!</button>}
    </form>
  );
}

function Werten({ s, dabei }: { s: SlfSicht; dabei: boolean }) {
  const { stand: { ich }, tu, name } = useZimmer();
  const gegen = (u: string, i: number) => s.einspruch.find(([wer, sp]) => wer === u && sp === i)?.[2] ?? [];
  return (
    <>
      {!s.sieger && <p>Stimmt eine Antwort nicht? Tippe darauf und erheb Einspruch.</p>}
      <div className="tabelle"><table className="slftabelle">
        <thead><tr><th scope="col">Name</th>{s.spalten.map((sp) => <th key={sp} scope="col">{sp}</th>)}<th scope="col">Summe</th></tr></thead>
        <tbody>{s.leute.map((u) => (
          <tr key={u}><th scope="row">{name(u)}</th>
            {s.antworten[u].map((a, i) => {
              const n = gegen(u, i);
              const p = s.wertung[u][i];
              return <td key={i} data-null={!p}><button disabled={!dabei || u === ich.uid || !a || !!s.sieger} aria-pressed={n.includes(ich.uid)} onClick={() => tu("spielzug", { art: "einspruch", wer: u, spalte: i })}>
                <span>{a || "nichts"}</span><small>{p}{n.length > 0 && `, ${n.length} dagegen`}</small></button></td>;
            })}
            <td className="note">{s.wertung[u].reduce((x, y) => x + y, 0)}</td></tr>
        ))}</tbody>
      </table></div>
      {!s.sieger && dabei && (s.bereit.includes(ich.uid) ? <p>Warte auf {s.leute.filter((u) => !s.bereit.includes(u)).map(name).join(", ")}.</p>
        : <Knopf className="gross" tu={() => tu("spielzug", { art: "bereit" })}>Passt so</Knopf>)}
    </>
  );
}
