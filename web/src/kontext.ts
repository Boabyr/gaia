import { createContext, useContext, useEffect, useState } from "react";
import type { Antwort, Stand } from "./typen";

export type Seite = "heute" | "katze" | "spiele" | "quiz" | "lernen" | "pinnwand" | "musik" | "ich" | "rueckblick" | "direktion";

export type Zimmer = {
  stand: Stand;
  /** Schickt eine Aktion und zeigt die Meldung. Liefert null, wenn es nicht ging. */
  tu: (aktion: string, mehr?: object) => Promise<Antwort | null>;
  name: (uid: string) => string;
  gehe: (seite: Seite) => void;
};

export const ZimmerKontext = createContext<Zimmer | null>(null);
export const useZimmer = () => useContext(ZimmerKontext)!;

/** Aktuelle Zeit, tickt nur, wo sie gebraucht wird. */
export function useUhr(takt = 1000): number {
  const [jetzt, setJetzt] = useState(Date.now);
  useEffect(() => {
    const t = setInterval(() => setJetzt(Date.now()), takt);
    return () => clearInterval(t);
  }, [takt]);
  return jetzt;
}

const wien = (optionen: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("de-AT", { timeZone: "Europe/Vienna", ...optionen });
const formate = {
  tag: wien({ weekday: "short", day: "numeric", month: "numeric" }),
  lang: wien({ weekday: "long", day: "numeric", month: "long" }),
  zeit: wien({ hour: "2-digit", minute: "2-digit" }),
};
export const datum = (iso: string | number, art: keyof typeof formate = "tag") => formate[art].format(new Date(iso));

export const stunden = (minuten: number) =>
  minuten < 60 ? `${minuten} min` : `${Math.floor(minuten / 60)} h${minuten % 60 ? ` ${minuten % 60} min` : ""}`;

export const uhrwerk = (ms: number) => {
  const s = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
};
