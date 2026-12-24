import { useEffect, useState } from "react";
import { KatzenBild } from "../KatzenBild";
import { datum, useUhr, useZimmer } from "../kontext";
import { Feld, Heft, Knopf } from "../teile";
import type { Fell, Pflege } from "../typen";

const FELLNAMEN: Record<Fell, string> = { grau: "Grau getigert", rot: "Rot getigert", schwarz: "Schwarz", weiss: "Weiß", dreifarbig: "Glückskatze" };

export function KatzenSeite() {
  const { stand, tu } = useZimmer();
  const k = stand.katze;
  const jetzt = useUhr(15000);
  const [aktion, setAktion] = useState<Pflege | null>(null);
  const stunde = Number(datum(jetzt, "zeit").slice(0, 2));
  const name = k.name || "Deine Katze";

  useEffect(() => {
    if (!aktion) return;
    const t = setTimeout(() => setAktion(null), 2600);
    return () => clearTimeout(t);
  }, [aktion]);

  async function pflege(was: Pflege) {
    if (await tu("katze_pflegen", { was })) setAktion(was);
  }
  const pause = (was: "kuscheln" | "spielen") => {
    const bis = k.frei[was];
    return bis && new Date(bis).getTime() > jetzt ? bis : null;
  };
  const geht = k.gesund && !k.schlaeft;
  const doppelt = { spielen: k.event === "bonus_spielen", kuscheln: k.event === "kuscheltag" };

  return (
    <Heft titel={name} rand={
      <>
        <section>
          <h2>Steckbrief</h2>
          <dl className="steckbrief">
            <dt>Alter</dt><dd>{k.tage} {k.tage === 1 ? "Tag" : "Tage"}, {k.phase}</dd>
            <dt>Gesundheit</dt><dd>{k.gesund ? "gesund" : "krank"}</dd>
            <dt>Gefressen</dt><dd>{k.gefuettert} von {k.futter_max} Portionen</dd>
            <dt>Schlafenszeit</dt><dd>{k.event === "schlaeft_frueh" ? "20" : "22"} bis 6 Uhr</dd>
          </dl>
        </section>
        <Aussehen key={k.name + k.fell} />
      </>
    }>
      <KatzenBild fell={k.fell} phase={k.phase} gesund={k.gesund} schlaeft={k.schlaeft} muerrisch={k.event === "mürrisch"}
        aktion={aktion} nacht={stunde < 7 || stunde >= 18} />
      <p className="katzen-text">
        {!k.gesund ? `${name} hat Fieber. Der Tierarzt hilft für ${k.arzt} Coins.`
          : k.schlaeft ? `${name} schläft bis 6 Uhr. Nicht aufwecken!`
          : k.event_text ?? (k.gefuettert ? `${name} beobachtet den Schulhof.` : `${name} schaut immer wieder zum Napf.`)}
      </p>
      <div className="pflege">
        <Knopf disabled={!geht || k.gefuettert >= k.futter_max} tu={() => pflege("fuettern")}>
          Füttern<small>{k.gefuettert >= k.futter_max ? "satt für heute" : `+${k.coins.fuettern} Coins`}</small>
        </Knopf>
        <Knopf disabled={!geht || !!pause("kuscheln") || k.event === "mürrisch"} tu={() => pflege("kuscheln")}>
          Streicheln<small>{pause("kuscheln") ? `ab ${datum(pause("kuscheln")!, "zeit")} Uhr` : k.event === "mürrisch" ? "heute lieber nicht" : `+${k.coins.kuscheln * (doppelt.kuscheln ? 2 : 1)} Coins`}</small>
        </Knopf>
        <Knopf disabled={!geht || !!pause("spielen")} tu={() => pflege("spielen")}>
          Spielen<small>{pause("spielen") ? `ab ${datum(pause("spielen")!, "zeit")} Uhr` : `+${k.coins.spielen * (doppelt.spielen ? 2 : 1)} Coins`}</small>
        </Knopf>
        {!k.gesund && <Knopf className="rot" tu={() => tu("katze_arzt")}>Zum Tierarzt<small>{k.arzt} Coins, du hast {stand.ich.coins}</small></Knopf>}
      </div>
    </Heft>
  );
}

function Aussehen() {
  const { stand: { katze: k }, tu } = useZimmer();
  const [name, setName] = useState(k.name);
  const [fell, setFell] = useState(k.fell);
  return (
    <section>
      <h2>Name und Fell</h2>
      <Feld text="Name"><input value={name} maxLength={20} onChange={(e) => setName(e.target.value)} placeholder="Mieze" /></Feld>
      <div className="felle" role="group" aria-label="Fell">
        {k.felle.map((f) => <button key={f} type="button" className={`fell ${f}`} aria-pressed={f === fell} aria-label={FELLNAMEN[f]} title={FELLNAMEN[f]} onClick={() => setFell(f)} />)}
      </div>
      <Knopf disabled={name === k.name && fell === k.fell} tu={() => tu("katze_anpassen", { name, fell })}>Speichern</Knopf>
    </section>
  );
}
