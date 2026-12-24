import { useZimmer } from "../kontext";

/** Die letzten Ereignisse am Tisch; {uid} steht für einen Namen. */
export function Verlauf({ zeilen }: { zeilen: string[] }) {
  const { name } = useZimmer();
  return <ul className="verlauf" aria-live="polite">{zeilen.slice(-4).map((z, i) => <li key={i + z}>{z.replace(/\{(\w+)\}/g, (_, u) => name(u))}</li>)}</ul>;
}
