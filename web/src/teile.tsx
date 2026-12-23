import { useState, type ButtonHTMLAttributes, type FormEvent, type ReactNode } from "react";
import { useZimmer } from "./kontext";
import type { Paar } from "./typen";

/** Der Bot schreibt Discord-Markdown; hier genügt fett. */
export function Text({ children }: { children: string }) {
  return <>{children.replace(/[`_]/g, "").split("**").map((t, i) => (i % 2 ? <b key={i}>{t}</b> : t))}</>;
}

export function Knopf({ tu, className = "", ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { tu: () => unknown }) {
  const [laeuft, setLaeuft] = useState(false);
  return (
    <button
      type="button" {...rest} className={`knopf ${className}`} disabled={rest.disabled || laeuft}
      onClick={async () => {
        setLaeuft(true);
        try { await tu(); } finally { setLaeuft(false); }
      }}
    />
  );
}

/** Formular, das sich nach dem Erfolg leert (über key). */
export function Formular({ aktion, werte, knopf, children, fertig }: {
  aktion: string; werte: (f: FormData) => object; knopf: string; children: ReactNode; fertig?: () => void;
}) {
  const { tu } = useZimmer();
  const [runde, setRunde] = useState(0);
  const [laeuft, setLaeuft] = useState(false);
  async function schicke(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setLaeuft(true);
    const antwort = await tu(aktion, werte(new FormData(e.currentTarget)));
    setLaeuft(false);
    if (antwort) {
      setRunde((n) => n + 1);
      fertig?.();
    }
  }
  return (
    <form key={runde} className="formular" onSubmit={schicke}>
      {children}
      <button className="knopf" disabled={laeuft}>{knopf}</button>
    </form>
  );
}

export function Feld({ text, children }: { text: string; children: ReactNode }) {
  return <label className="feld"><span>{text}</span>{children}</label>;
}

export function Bild({ uid, gross }: { uid: string; gross?: boolean }) {
  const { name } = useZimmer();
  const [fehlt, setFehlt] = useState(false);
  const klasse = `bild${gross ? " gross" : ""}`;
  if (fehlt || uid.startsWith("pc")) return <span className={klasse} aria-hidden>{name(uid).slice(0, 1)}</span>;
  return <img className={klasse} src={`/api/bild/${uid}`} alt="" loading="lazy" onError={() => setFehlt(true)} />;
}

export function Person({ uid, children }: { uid: string; children?: ReactNode }) {
  const { name, stand } = useZimmer();
  return (
    <span className="person">
      <Bild uid={uid} />
      <span>{name(uid)}{uid === stand.ich.uid && " (du)"}{children && <small>{children}</small>}</span>
    </span>
  );
}

export function Rangliste({ werte, einheit, leer }: { werte: Paar[]; einheit: (n: number) => string; leer: string }) {
  const { stand } = useZimmer();
  if (!werte.length) return <p className="leer">{leer}</p>;
  return (
    <ol className="rang">
      {werte.map(([uid, menge]) => (
        <li key={uid} className={uid === stand.ich.uid ? "ich" : ""}><Person uid={uid} /><b>{einheit(menge)}</b></li>
      ))}
    </ol>
  );
}

export function Balken({ ist, ziel, text }: { ist: number; ziel: number; text: string }) {
  return (
    <div className="balken" role="progressbar" aria-valuemin={0} aria-valuemax={ziel} aria-valuenow={Math.min(ist, ziel)} aria-label={text}>
      <span style={{ width: `${Math.min(100, (ist / Math.max(1, ziel)) * 100)}%` }} />
    </div>
  );
}

/** Heftseite: links der Inhalt, rechts vom roten Strich der Korrekturrand. */
export function Heft({ titel, children, rand }: { titel: string; children: ReactNode; rand?: ReactNode }) {
  return (
    <div className={`heft${rand ? "" : " ohne-rand"}`}>
      <div className="blatt"><h1>{titel}</h1>{children}</div>
      {rand && <aside className="rand">{rand}</aside>}
    </div>
  );
}

export function Umschalter<T extends string>({ werte, wert, setze, name }: {
  werte: [T, string][]; wert: T; setze: (w: T) => void; name: string;
}) {
  return (
    <div className="umschalter" role="group" aria-label={name}>
      {werte.map(([w, text]) => (
        <button key={w} type="button" aria-pressed={w === wert} onClick={() => setze(w)}>{text}</button>
      ))}
    </div>
  );
}
