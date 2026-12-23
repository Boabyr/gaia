import { anmelden } from "./discord";
import type { Antwort, MusikStand, Stand, Tisch, TischKurz } from "./typen";

async function rufe<T>(pfad: string, body?: object, zweiter = false): Promise<T> {
  const token = await anmelden(zweiter);
  let antwort: Response;
  try {
    antwort = await fetch(pfad, {
      method: body ? "POST" : "GET",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new Error("Keine Verbindung zum Lehrerzimmer.");
  }
  // Der Zugang läuft nach ein paar Tagen ab: einmal neu anmelden
  if (antwort.status === 401 && !zweiter) return rufe(pfad, body, true);
  const daten = await antwort.json().catch(() => ({}));
  if (!antwort.ok) throw new Error(daten.fehler || "Da ist etwas schiefgegangen.");
  return daten;
}

export const holeStand = () => rufe<Stand>("/api/stand");
export const holeTisch = () => rufe<{ tisch: Tisch | null; tische: TischKurz[] }>("/api/tisch");
export const holeMusik = () => rufe<MusikStand>("/api/musik");
export const schicke = (aktion: string, mehr: object = {}) => rufe<Antwort>("/api/aktion", { ...mehr, aktion });
