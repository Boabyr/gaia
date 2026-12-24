/** Was der Bot unter /api liefert (cogs/lehrerzimmer.py). Zeiten sind ISO-Texte. */
export type Paar = [uid: string, menge: number];

export type Ich = {
  uid: string; admin: boolean; mod: boolean; coins: number; xp: number; level: number; titel: string;
  ab: number; bis: number; rest: number; naechster_titel: string | null; serie: number; serie_max: number;
  nachrichten: number; tagesbonus: boolean; bonus_coins: number;
  orden: { level: number; name: string; da: boolean }[];
  faecher: { emoji: string; name: string; text: string; hat: boolean }[];
  geburtstag: string | null;
  erinnerungen: { nr: number; text: string; wann: string }[];
};

export type Fell = "grau" | "rot" | "schwarz" | "weiss" | "dreifarbig";
export type Katze = {
  name: string; fell: Fell; felle: Fell[]; phase: string; tage: number; gesund: boolean; schlaeft: boolean;
  event: string | null; event_text: string | null; gefuettert: number; futter_max: number;
  frei: { kuscheln: string | null; spielen: string | null };
  coins: Record<Pflege, number>; arzt: number;
};
export type Pflege = "fuettern" | "kuscheln" | "spielen";

export type Zusage = "ja" | "vielleicht" | "nein";
export type Treffen = { nr: number; titel: string; ort: string; von: string; beginn: string; antworten: Record<string, Zusage> };
export type Wochenziel = {
  text: string; ziel: number; ist: number; leute: Record<string, number>; geschafft: boolean;
  tage: number; xp: number; coins: number;
};
export type Zeitraum = "woche" | "monat" | "alltime";
export type Abwesenheit = { id: number; uid: string; von: string | null; bis: string; grund: string; weg: boolean };

export type Stand = {
  ich: Ich;
  namen: Record<string, string>;
  katze: Katze;
  advent: { tag: number; quiz: boolean; offen: boolean; geloest: boolean; text: string | null } | null;
  wochenziel: Wochenziel;
  treffen: Treffen[];
  lernen: {
    fokus: { start: string; ende: string; minuten: number; fach: string } | null;
    andere: { uid: string; fach: string; ende: string }[];
    tage: number[]; heute: number; gesamt: number; min: number; max: number; bonus_ab: number; bonus_coins: number;
  };
  quiz: { faecher: string[]; xp: number; coins: number; rang: { uid: string; richtig: number; versuche: number }[] };
  ranglisten: Record<Zeitraum, { xp: Paar[]; lernzeit: Paar[] }>;
  shop: { key: string; name: string; price: number; description: string; hat: boolean }[];
  sprueche: { nr: number; uid: string; text: string; von: string; datum: string }[];
  beitraege: { nr: string; uid: string; text: string; sterne: number; kanal: string; url: string; datum: string }[];
  ereignisse: { tage: number; datum: string; art: "geburtstag" | "feiertag"; was: string }[];
  abwesend: Abwesenheit[];
  spiele: {
    tische: TischKurz[]; faecher: string[]; xp: number; coins: number; kopfrechnen: Paar[];
    regeln: Record<Spielart, { name: string; min: number; max: number }>;
  };
  rueckblick: {
    schuljahr: string;
    bereiche: { art: string; text: string; ich: number; alle: number; beste: Paar[] }[];
    monate: { monat: string; lernminuten: number; nachrichten: number }[];
  };
  moderation: {
    worte: string[]; vorschlaege: string[];
    rollen: {
      braucht: { zweck: string; name: string; rolle: string | null; heisst: string | null; problem: string | null; zugeordnet: boolean; vorschlag: { id: string; name: string } | null }[];
      server: { id: string; name: string; leute: number; problem: string | null }[];
    };
  } | null;
};

export type Stueck = { vid: string; titel: string; von: string; stern: boolean };
export type MusikStand = {
  kanal: string | null; mein_kanal: string | null; dabei: boolean;
  laeuft: (Stueck & { dauer: number; position: number }) | null; laedt: Stueck | null; pausiert: boolean;
  schlange: Stueck[]; stimmen: number; gestimmt: boolean; noetig: number; stufe: number; stufen: number;
  auswahl: boolean; hinweis: string | null; sammlung: Stueck[];
};

export type Frage = { fach: string; frage: string; antworten: string[] };
export type Antwort = { meldung?: string; stand?: Stand; tisch?: Tisch | null; frage?: Frage; richtig?: boolean; loesung?: number; musik?: MusikStand };

// --- Spiele ------------------------------------------------------------------------------
export type Spielart = "letzte_stunde" | "schnapsen" | "dreierschnapsen" | "bauernschnapsen" | "galgen" | "stadt_land_fluss" | "kaesekaestchen" | "kopfrechnen";
export type TischKurz = { nr: number; art: Spielart; leute: string[]; laeuft: boolean; platz: boolean };
export type Tisch = {
  nr: number; art: Spielart; gastgeber: string; leute: string[]; computer: number; min: number; max: number;
  mit_computer: boolean; siege: Record<string, number>; laeuft: boolean; eingeladen: boolean;
  spiel: unknown;
};
export type SpielBasis = { leute: string[]; sieger: string[] | null; verlauf: string[] };
export type Fachfarbe = "mathe" | "physik" | "biologie" | "chemie";
export type LetzteStundeSicht = SpielBasis & {
  dran: string | null; rest: number; hand: string[]; spielbar: string[]; gezogen: string | null;
  karten: Record<string, number>; oben: string; fach: Fachfarbe; richtung: 1 | -1; vergessen: string | null;
  stapel: number; gelegt: number;
};
export type Schnapsfarbe = "eichel" | "laub" | "herz" | "schelle";
export type SchnapsSicht = SpielBasis & {
  dran: string | null; rest: number; phase: "trumpf" | "ansage" | "talon" | "spiel" | "abrechnung"; ziel: number;
  trumpf: Schnapsfarbe | null; hand: string[]; spielbar: string[]; druecken?: boolean;
  moeglich: { art: string; text: string; erklaert?: string; farbe?: Schnapsfarbe | ""; was?: string }[];
  stich: [wer: string, karte: string][]; letzter: { karten: [wer: string, karte: string][]; sieger: string } | null;
  stiche: Record<string, number>; augen: number | null; punkte: Record<string, number>;
  spieler: string | null; ansage: string; kontra: string; gebote?: Record<string, string>;
  ergebnis: { grund: string; wert: number; sieger: string[] } | null; bereit: string[];
  talon: number; offen: string | null; zugedreht: string | null; partner: string | null; setzt_aus: string | null;
};
export type KaeseSicht = SpielBasis & {
  dran: string | null; rest: number; seite: number; striche: Record<string, string>;
  felder: Record<string, string>; letzter: string | null; punkte: Record<string, number>;
};
export type GalgenSicht = SpielBasis & {
  fach: string; hinweis: string; steller: string | null; max: number; wort: (string | null)[];
  geraten: string[]; fehlversuche: string[];
};
export type SlfSicht = SpielBasis & {
  spalten: string[]; runde: number; runden: number; buchstabe: string; phase: "schreiben" | "werten"; rest: number;
  gestoppt: string | null; antworten: Record<string, string[]>; punkte: Record<string, number>; bereit: string[];
  wertung: Record<string, number[]>; einspruch: [wer: string, spalte: number, von: string[]][];
};
export type RechnenSicht = SpielBasis & {
  vorlauf: number; rest: number; dauer: number; nummer: number; richtig: boolean | null;
  aufgabe: string | null; punkte: Record<string, number>;
};
