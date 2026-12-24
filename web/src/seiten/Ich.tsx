import { useState } from "react";
import { datum, useZimmer } from "../kontext";
import { Balken, Bild, Feld, Formular, Heft, Knopf, Rangliste, Umschalter } from "../teile";
import type { Zeitraum } from "../typen";

export function IchSeite() {
  const { stand, tu, name } = useZimmer();
  const { ich, shop, abwesend } = stand;
  const [zeitraum, setZeitraum] = useState<Zeitraum>("alltime");
  const [monat, tag] = ich.geburtstag?.split("-") ?? [];
  const meine = abwesend.filter((a) => a.uid === ich.uid);
  return (
    <Heft titel={name(ich.uid)} rand={
      <section>
        <h2>Rangliste</h2>
        <Umschalter name="Zeitraum" wert={zeitraum} setze={setZeitraum} werte={[["woche", "Woche"], ["monat", "Monat"], ["alltime", "Immer"]]} />
        <Rangliste werte={stand.ranglisten[zeitraum].xp} einheit={(n) => `${n} XP`} leer="In diesem Zeitraum hat noch niemand XP gesammelt." />
      </section>
    }>
      <section className="ausweis">
        <Bild uid={ich.uid} gross />
        <div>
          <p className="titel">{ich.titel}</p>
          <p>Level {ich.level} mit {ich.xp} XP{ich.naechster_titel ? `, noch ${ich.rest} bis „${ich.naechster_titel}“` : ""}</p>
          <Balken ist={ich.xp - ich.ab} ziel={ich.bis - ich.ab} text="Fortschritt zum nächsten Level" />
          <p>{ich.coins} MoodleCoins, {ich.serie} {ich.serie === 1 ? "Tag" : "Tage"} am Stück aktiv (Rekord {ich.serie_max}), {ich.nachrichten} Nachrichten</p>
          <ul className="orden">{ich.orden.map((o) => <li key={o.name} data-da={o.da} title={o.da ? "erreicht" : `ab Level ${o.level}`}>{o.name}{!o.da && <small> ab Level {o.level}</small>}</li>)}</ul>
        </div>
      </section>

      <h2>Shop</h2>
      <ul className="aufgaben">
        {shop.map((i) => (
          <li key={i.key}><span><b>{i.name}</b><small>{i.description}</small></span>
            {i.hat ? <span className="gut">Gehört dir</span>
              : <Knopf disabled={ich.coins < i.price} tu={() => tu("kaufen", { artikel: i.key })}>{ich.coins < i.price ? `Noch ${i.price - ich.coins} Coins` : `Für ${i.price} Coins kaufen`}</Knopf>}</li>
        ))}
      </ul>

      {ich.faecher.length > 0 && <>
        <h2>Deine Fächer</h2>
        <div className="faecher">{ich.faecher.map((f) => (
          <button key={f.name} type="button" className="reiter" aria-pressed={f.hat} title={f.text} onClick={() => tu("fach", { name: f.name, an: !f.hat })}>{f.emoji} {f.name}</button>
        ))}</div>
      </>}

      <h2>Erinnerungen</h2>
      <ul className="aufgaben">
        {ich.erinnerungen.map((e) => (
          <li key={e.nr}><span><b>{e.text}</b><small>{datum(e.wann)}, {datum(e.wann, "zeit")} Uhr</small></span><Knopf className="leise" tu={() => tu("erinnerung_weg", { nr: e.nr })}>Löschen</Knopf></li>
        ))}
      </ul>
      <Formular aktion="erinnerung_neu" knopf="Erinnern" werte={(f) => Object.fromEntries(f)}>
        <div className="nebeneinander">
          <Feld text="Woran?"><input name="text" required maxLength={300} placeholder="Skript hochladen" /></Feld>
          <Feld text="Wann (Wiener Zeit)"><input name="wann" type="datetime-local" required /></Feld>
        </div>
      </Formular>

      <h2>Abwesenheit</h2>
      <ul className="aufgaben">
        {meine.map((a) => (
          <li key={a.id}><span><b>{a.von ? `${datum(a.von)} bis ${datum(a.bis)}` : `Bis ${datum(a.bis)}`}</b><small>{a.grund}</small></span>
            <Knopf className="leise" tu={() => tu("abwesend_weg", { id: a.id })}>{a.weg ? "Ich bin zurück" : "Streichen"}</Knopf></li>
        ))}
      </ul>
      <Formular aktion="abwesend" knopf="Eintragen" werte={(f) => Object.fromEntries(f)}>
        <div className="nebeneinander">
          <Feld text="Von"><input name="von" type="date" required /></Feld>
          <Feld text="Bis"><input name="bis" type="date" required /></Feld>
          <Feld text="Grund (wenn du magst)"><input name="grund" maxLength={100} placeholder="Schikurs" /></Feld>
        </div>
      </Formular>

      <h2>Geburtstag</h2>
      {ich.geburtstag ? (
        <p>Eingetragen ist der {Number(tag)}.{Number(monat)}. <Knopf className="leise" tu={() => tu("geburtstag", { datum: null })}>Löschen</Knopf></p>
      ) : (
        <Formular aktion="geburtstag" knopf="Eintragen" werte={(f) => Object.fromEntries(f)}>
          <Feld text="Tag und Monat"><input name="datum" required placeholder="24.12." pattern="\d{1,2}\.\d{1,2}\.?" inputMode="decimal" /></Feld>
        </Formular>
      )}

      <h2>Wort melden</h2>
      <p>Gibt es ein Wort, das hier niemand schreiben sollte? Die Moderation entscheidet darüber.</p>
      <Formular aktion="wort_vorschlagen" knopf="Vorschlagen" werte={(f) => Object.fromEntries(f)}>
        <Feld text="Wort"><input name="wort" required maxLength={50} /></Feld>
      </Formular>
    </Heft>
  );
}
