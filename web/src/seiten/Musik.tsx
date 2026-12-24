import { useCallback, useEffect, useRef, useState } from "react";
import { holeMusik } from "../api";
import { uhrwerk, useUhr, useZimmer } from "../kontext";
import { Balken, Heft, Knopf } from "../teile";
import type { MusikStand, Stueck } from "../typen";

const TAKT = 3000;

export function Musik() {
  const { tu, name } = useZimmer();
  const [musik, setMusik] = useState<(MusikStand & { seit: number }) | null>(null);
  const [wunsch, setWunsch] = useState("");
  const [suche, setSuche] = useState("");
  // Zählt eigene Aktionen: Eine ältere Abfrage darf den neueren Stand nicht überschreiben
  const zug = useRef(0);
  const zeige = useCallback((m: MusikStand) => setMusik({ ...m, seit: Date.now() }), []);

  useEffect(() => {
    let aktiv = true;
    let t: ReturnType<typeof setTimeout>;
    const frage = async () => {
      const vorher = zug.current;
      try {
        const neu = await holeMusik();
        if (aktiv && vorher === zug.current) zeige(neu);
      } catch { /* der nächste Versuch kommt gleich */ }
      if (aktiv) t = setTimeout(frage, TAKT);
    };
    void frage();
    return () => { aktiv = false; clearTimeout(t); };
  }, [zeige]);

  const bediene = async (was: string, wert?: string | boolean) => {
    zug.current++;
    const antwort = await tu("musik", { was, wert });
    zug.current++;
    if (antwort?.musik) zeige(antwort.musik);
    return antwort !== null;
  };

  if (!musik) return <Heft titel="Musik"><p className="leer">Einen Moment …</p></Heft>;
  const { laeuft, laedt, schlange, sammlung, mein_kanal } = musik;
  const von = (s: Stueck) => (s.von === "gaia" ? "Gaia" : name(s.von));
  const gesucht = suche.trim().toLowerCase();
  const treffer = sammlung.filter((s) => `${s.titel} ${von(s)}`.toLowerCase().includes(gesucht));
  const wartet = new Set([...schlange, ...(laedt ? [laedt] : [])].map((s) => s.vid));

  return (
    <Heft titel="Musik" rand={
      <>
        <section>
          <h2>Als Nächstes</h2>
          {laedt && <p className="leer">„{laedt.titel}“ wird geladen …</p>}
          {!laedt && schlange.length === 0 && <p className="leer">{musik.auswahl ? "Es wartet nichts. Gaia sucht danach etwas mit Stern aus." : "Es wartet nichts."}</p>}
          <ol className="wartend">{schlange.map((s) => (
            <li key={s.vid}><span>{s.titel}<small>{von(s)}</small></span>
              <Knopf className="leise" aria-label={`${s.titel} entfernen`} tu={() => bediene("weg", s.vid)}>Weg</Knopf></li>
          ))}</ol>
        </section>
        <section>
          <h2>Wenn nichts wartet</h2>
          <label className="haken-feld"><input type="checkbox" checked={musik.auswahl} onChange={(e) => void bediene("auswahl", e.target.checked)} /> Gaia sucht Stücke mit Stern aus</label>
        </section>
        {musik.kanal && <section><h2>{musik.kanal}</h2><p>Gaia sitzt in diesem Sprachkanal.</p><Knopf className="leise" tu={() => bediene("stopp")}>Musik beenden</Knopf></section>}
      </>
    }>
      <p>{mein_kanal ? <>Du sitzt in <b>{mein_kanal}</b>. Was du aussuchst, hören dort alle.</> : "Setz dich in Discord in einen Sprachkanal, dann kannst du hier Musik aussuchen und steuern."}</p>
      <Kassette musik={musik} von={laeuft && von(laeuft)} />
      {musik.hinweis && <p className="schlecht">{musik.hinweis}</p>}
      <div className="knopfreihe tasten-deck">
        <Knopf disabled={!laeuft} tu={() => bediene(musik.pausiert ? "weiter" : "pause")}>{musik.pausiert ? "Weiter" : "Pause"}</Knopf>
        <Knopf disabled={!laeuft || musik.gestimmt} tu={() => bediene("naechstes")}>Nächstes Stück{musik.stimmen > 0 && <small>{musik.stimmen} von {musik.noetig} Stimmen</small>}</Knopf>
        <span className="lautstaerke" role="group" aria-label={`Lautstärke ${musik.stufe + 1} von ${musik.stufen}`}>
          <Knopf className="leise" disabled={musik.stufe === 0} tu={() => bediene("leiser")}>Leiser</Knopf>
          <span aria-hidden>{Array.from({ length: musik.stufen }, (_, i) => <i key={i} data-an={i <= musik.stufe} style={{ height: 8 + i * 5 }} />)}</span>
          <Knopf className="leise" disabled={musik.stufe === musik.stufen - 1} tu={() => bediene("lauter")}>Lauter</Knopf>
        </span>
      </div>
      <h2>Etwas wünschen</h2>
      <form className="wunsch" onSubmit={async (e) => { e.preventDefault(); if (await bediene("dazu", wunsch)) setWunsch(""); }}>
        <input value={wunsch} onChange={(e) => setWunsch(e.target.value)} required aria-label="Link zu YouTube" placeholder="Link zu einem YouTube-Video" />
        <button className="knopf">In die Warteschlange</button>
      </form>
      <h2>Unsere Sammlung</h2>
      {sammlung.length === 0 ? <p className="leer">Noch leer. Jeder Wunsch landet hier, damit ihr ihn später wiederfindet.</p> : <>
        <input value={suche} onChange={(e) => setSuche(e.target.value)} aria-label="Sammlung durchsuchen" placeholder="Titel oder Name suchen" />
        <ul className="aufgaben sammlung">{treffer.map((s) => (
          <li key={s.vid}>
            <button className="stern" aria-pressed={s.stern} aria-label={`Stern für ${s.titel}`} onClick={() => void bediene("stern", s.vid)}>{s.stern ? "★" : "☆"}</button>
            <span>{s.titel}<small>{von(s)}</small></span>
            <Knopf className="leise" disabled={wartet.has(s.vid)} tu={() => bediene("dazu", s.vid)}>{wartet.has(s.vid) ? "Wartet" : "Abspielen"}</Knopf>
          </li>
        ))}</ul>
        {treffer.length === 0 && <p className="leer">Nichts gefunden.</p>}
      </>}
    </Heft>
  );
}

function Kassette({ musik: { laeuft, laedt, pausiert, seit }, von }: { musik: MusikStand & { seit: number }; von: string | null }) {
  const jetzt = useUhr(500);
  const stelle = laeuft ? Math.min(laeuft.dauer, laeuft.position + (pausiert ? 0 : Math.max(0, jetzt - seit) / 1000)) : 0;
  const anteil = laeuft ? stelle / laeuft.dauer : 0;
  const titel = laeuft?.titel ?? (laedt ? "Wird eingelegt …" : "Leere Kassette");
  return (
    <div className="kassette" data-laeuft={!!laeuft && !pausiert}>
      <svg viewBox="0 0 480 250" aria-hidden>
        <rect x="4" y="4" width="472" height="242" rx="16" fill="#2b3444" />
        <rect x="26" y="22" width="428" height="164" rx="8" fill="#fdfbf2" />
        <path d="M26 138h428M26 150h428" stroke="#d4402f" strokeWidth="7" />
        <rect x="26" y="162" width="428" height="24" fill="#eeb422" />
        <rect x="112" y="98" width="256" height="76" rx="38" fill="#2b3444" />
        <rect x="196" y="108" width="88" height="56" rx="5" fill="#101722" />
        {/* Das Band wandert von links nach rechts */}
        <circle cx="196" cy="136" r={24 + 26 * (1 - anteil)} fill="#5b3b28" clipPath="url(#fenster)" />
        <circle cx="284" cy="136" r={24 + 26 * anteil} fill="#5b3b28" clipPath="url(#fenster)" />
        <clipPath id="fenster"><rect x="196" y="108" width="88" height="56" rx="5" /></clipPath>
        {[152, 328].map((x) => (
          <g key={x} transform={`translate(${x} 136)`}><circle r="25" fill="#fff" /><g className="spule">
            <circle r="17" fill="#2b3444" />{[0, 60, 120, 180, 240, 300].map((w) => <rect key={w} x="-3" y="-17" width="6" height="9" fill="#fff" transform={`rotate(${w})`} />)}
          </g></g>
        ))}
        <path d="M96 246l16-42h256l16 42z" fill="#3b475c" />
        <circle cx="136" cy="226" r="7" fill="#101722" /><circle cx="344" cy="226" r="7" fill="#101722" />
      </svg>
      <p className="etikett"><b>{titel}</b>{von && <small>ausgesucht von {von}</small>}</p>
      {laeuft && <div className="bandzeit"><Balken ist={stelle} ziel={laeuft.dauer} text="Fortschritt" /><span>{uhrwerk(stelle * 1000)} von {uhrwerk(laeuft.dauer * 1000)}</span></div>}
    </div>
  );
}
