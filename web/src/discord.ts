import { DiscordSDK } from "@discord/embedded-app-sdk";

let sdk: DiscordSDK | null = null;
let laufend: Promise<string> | null = null;

/** Discord hängt frame_id an, wenn die Seite als Activity läuft. */
const inDiscord = () => new URLSearchParams(window.location.search).has("frame_id");

async function hole<T>(pfad: string, body?: object): Promise<T> {
  const antwort = await fetch(pfad, body && {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  const daten = await antwort.json().catch(() => ({}));
  if (!antwort.ok) throw new Error(daten.fehler || "Das Lehrerzimmer ist gerade nicht erreichbar.");
  return daten;
}

/** Im Browser muss sich die Person erst auf der Seite von Discord anmelden. */
export class BrauchtAnmeldung extends Error {
  constructor(readonly clientId: string) {
    super("Melde dich mit deinem Discord-Konto an. Gaia sieht dabei nur deinen Namen und dein Profilbild.");
  }
}
const rueckweg = () => `${window.location.origin}/`;

export function zuDiscord(clientId: string): void {
  const state = crypto.randomUUID();
  sessionStorage.setItem("state", state);
  window.location.assign("https://discord.com/oauth2/authorize?" + new URLSearchParams({
    client_id: clientId, response_type: "code", scope: "identify", prompt: "none", redirect_uri: rueckweg(), state,
  }));
}

async function imBrowser(neu: boolean): Promise<string> {
  if (neu) sessionStorage.removeItem("zugang");
  const da = sessionStorage.getItem("zugang");
  if (da) return da;
  const konfig = await hole<{ client_id: string; browser: boolean }>("/api/konfig");
  if (!konfig.browser) {
    throw new Error("Das Lehrerzimmer öffnet sich in Discord. Tippe dort /lehrerzimmer oder nimm den Aktivitäten-Knopf im Sprachkanal.");
  }
  const q = new URLSearchParams(window.location.search);
  const code = q.get("code");
  const passt = q.get("state") !== null && q.get("state") === sessionStorage.getItem("state");
  sessionStorage.removeItem("state");
  window.history.replaceState(null, "", "/");
  if (!code || !passt) throw new BrauchtAnmeldung(konfig.client_id);
  const { access_token } = await hole<{ access_token: string }>("/api/token", { code, rueckweg: rueckweg() });
  sessionStorage.setItem("zugang", access_token);
  return access_token;
}

async function meldeAn(neu: boolean): Promise<string> {
  // Nur mit `npm run dev`: Token von Hand, um ohne Discord zu entwickeln
  if (import.meta.env.DEV && localStorage.getItem("token")) return localStorage.getItem("token")!;
  if (!inDiscord()) return imBrowser(neu);
  const { client_id } = await hole<{ client_id: string }>("/api/konfig");
  // Nur einmal anlegen: Ein zweites ready() im selben Fenster bleibt hängen
  if (!sdk) sdk = new DiscordSDK(client_id);
  await sdk.ready();
  const { code } = await sdk.commands.authorize({
    client_id, response_type: "code", state: "", prompt: "none", scope: ["identify"],
  });
  const { access_token } = await hole<{ access_token: string }>("/api/token", { code });
  await sdk.commands.authenticate({ access_token });
  return access_token;
}

/** Meldet einmal an; mit `neu` oder nach einem Fehler von vorne. */
export function anmelden(neu = false): Promise<string> {
  if (neu || !laufend) {
    laufend = meldeAn(neu);
    laufend.catch(() => { laufend = null; });
  }
  return laufend;
}

/** Links öffnen sich aus einer Activity nur über Discord. */
export function oeffne(url: string): void {
  if (sdk) void sdk.commands.openExternalLink({ url });
  else window.open(url, "_blank", "noopener");
}
