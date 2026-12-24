import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { BrauchtAnmeldung, zuDiscord } from "./discord";
import { holeStand, holeTisch, schicke } from "./api";
import { ZimmerKontext, type Seite, type Zimmer } from "./kontext";
import { Direktion } from "./seiten/Direktion";
import { Heute } from "./seiten/Heute";
import { IchSeite } from "./seiten/Ich";
import { KatzenSeite } from "./seiten/Katze";
import { Lernen } from "./seiten/Lernen";
import { Musik } from "./seiten/Musik";
import { Pinnwand } from "./seiten/Pinnwand";
import { Quiz } from "./seiten/Quiz";
import { Rueckblick } from "./seiten/Rueckblick";
import { Spiele } from "./spiele/Spiele";
import { Text } from "./teile";
import type { Stand, Tisch, TischKurz } from "./typen";

const HEFTE: [Seite, string][] = [
  ["heute", "Heute"], ["katze", "Katze"], ["spiele", "Spiele"], ["quiz", "Quiz"], ["lernen", "Lernen"],
  ["musik", "Musik"], ["pinnwand", "Pinnwand"], ["ich", "Mein Fach"], ["rueckblick", "Schuljahr"], ["direktion", "Direktion"],
];

export function App() {
  const [stand, setStand] = useState<Stand | null>(null);
  const [tisch, setTisch] = useState<Tisch | null>(null);
  const [tische, setTische] = useState<TischKurz[]>([]);
  const [seite, setSeite] = useState<Seite>("heute");
  const [fehler, setFehler] = useState<string | null>(null);
  const [clientId, setClientId] = useState<string | null>(null);     // gesetzt: Anmeldung im Browser nötig
  const [meldung, setMeldung] = useState<{ text: string; schlecht: boolean; nr: number } | null>(null);
  const blatt = useRef<HTMLElement>(null);
  // Zählt eigene Aktionen: Eine Abfrage, die davor losging, darf den neueren Stand nicht überschreiben
  const zug = useRef(0);

  const melde = useCallback((text: string, schlecht = false) => setMeldung({ text, schlecht, nr: Date.now() }), []);

  const lade = useCallback(async () => {
    const vorher = zug.current;
    try {
      const neu = await holeStand();
      if (vorher === zug.current) setStand(neu);
      setFehler(null);
    } catch (e) {
      setFehler((e as Error).message);
      setClientId(e instanceof BrauchtAnmeldung ? e.clientId : null);
    }
  }, []);

  useEffect(() => {
    void lade();
    const t = setInterval(() => { if (!document.hidden) void lade(); }, 20000);
    return () => clearInterval(t);
  }, [lade]);

  // Am Tisch schnell nachsehen, sonst nur ein Lebenszeichen, damit der Platz bleibt
  const bereit = stand !== null;
  const takt = seite === "spiele" ? (tisch ? 1000 : 3000) : tisch ? 6000 : 0;
  useEffect(() => {
    if (!bereit || !takt) return;
    let aktiv = true;
    let t: ReturnType<typeof setTimeout>;
    const frage = async () => {
      const vorher = zug.current;
      try {
        const neu = await holeTisch();
        if (aktiv && vorher === zug.current) {
          setTisch(neu.tisch);
          setTische(neu.tische);
        }
      } catch { /* der nächste Versuch kommt gleich */ }
      if (aktiv) t = setTimeout(frage, takt);
    };
    void frage();
    return () => { aktiv = false; clearTimeout(t); };
  }, [bereit, takt]);

  useEffect(() => {
    if (!meldung) return;
    const t = setTimeout(() => setMeldung(null), 6000);
    return () => clearTimeout(t);
  }, [meldung]);

  const gehe = useCallback((s: Seite) => {
    setSeite(s);
    setMeldung(null);
    blatt.current?.scrollTo(0, 0);
  }, []);

  const tu = useCallback<Zimmer["tu"]>(async (aktion, mehr) => {
    zug.current++;
    try {
      const antwort = await schicke(aktion, mehr);
      zug.current++;
      if (antwort.stand) {
        setStand(antwort.stand);
        setTische(antwort.stand.spiele.tische);
      }
      if (antwort.tisch !== undefined) setTisch(antwort.tisch);
      if (antwort.meldung) melde(antwort.meldung);
      return antwort;
    } catch (e) {
      melde((e as Error).message, true);
      return null;
    }
  }, [melde]);

  const zimmer = useMemo<Zimmer | null>(
    () => stand && { stand, tu, gehe, name: (uid) => stand.namen[uid] ?? "Ehemalige" }, [stand, tu, gehe]);

  if (!zimmer) {
    return (
      <main className="empfang">
        <div className="tafel">
          <h1>Lehrerzimmer</h1>
          <p>{fehler ?? "Die Tür geht gleich auf …"}</p>
          {clientId ? <button className="knopf kreide" onClick={() => zuDiscord(clientId)}>Mit Discord anmelden</button>
            : fehler && <button className="knopf kreide" onClick={() => { setFehler(null); void lade(); }}>Noch einmal versuchen</button>}
        </div>
      </main>
    );
  }

  return (
    <ZimmerKontext.Provider value={zimmer}>
      <div className="zimmer">
        <nav aria-label="Bereiche">
          {HEFTE.filter(([s]) => s !== "direktion" || zimmer.stand.moderation).map(([s, text]) => (
            <button key={s} className={`umschlag ${s}`} aria-current={s === seite ? "page" : undefined} onClick={() => gehe(s)}>
              <span>{text}</span>
              {s === "spiele" && tisch && <i title="Du sitzt an einem Tisch" />}
            </button>
          ))}
        </nav>
        <main ref={blatt}>
          {seite === "heute" && <Heute />}
          {seite === "katze" && <KatzenSeite />}
          {seite === "spiele" && <Spiele tisch={tisch} tische={tische} />}
          {seite === "quiz" && <Quiz />}
          {seite === "lernen" && <Lernen />}
          {seite === "musik" && <Musik />}
          {seite === "pinnwand" && <Pinnwand />}
          {seite === "ich" && <IchSeite />}
          {seite === "rueckblick" && <Rueckblick />}
          {seite === "direktion" && zimmer.stand.moderation && <Direktion />}
        </main>
        <div className="zettel" aria-live="polite">
          {(meldung || fehler) && (
            <p key={meldung?.nr} className={meldung ? (meldung.schlecht ? "schlecht" : "") : "schlecht"}>
              <Text>{meldung?.text ?? fehler!}</Text>
            </p>
          )}
        </div>
      </div>
    </ZimmerKontext.Provider>
  );
}
