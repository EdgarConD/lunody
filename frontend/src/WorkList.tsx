import { useState } from "react";
import { Badge } from "./Badge";
import type { Item } from "./work";

const FEW = 3; // songs that wait, shown without asking for all
interface Props { items: Item[]; drop: (item: Item) => void; dropFiles: () => void }

/** The songs the app is working on, and the ones that wait for their turn. */
export function WorkList({ items, drop, dropFiles }: Props) {
  const [all, setAll] = useState(false);
  if (!items.length) return null;
  const going = items.filter((one) => !one.waits).length;
  const waiting = items.length - going;
  const files = items.filter((one) => one.file).length;
  const shown = all || waiting <= FEW + 1 ? items : items.slice(0, going + FEW);
  return (
    <section className="work" aria-label="En proceso">
      <header>
        <h2>En proceso</h2>
        <p role="status">{[going && `${going} en marcha`, waiting && `${waiting} en espera`].filter(Boolean).join(", ")}</p>
        {files > 1 && <button onClick={dropFiles}>Quitar las {files} por añadir</button>}
      </header>
      <ul>
        {shown.map((one) => (
          <li key={one.id} className={one.waits ? "waits" : ""}>
            <Badge kind={one.kind} state={one.waits ? "none" : "working"} />
            <div>
              <b>{one.song ? <a href={`#${one.song}`}>{one.name}</a> : one.name}</b>
              <span>{one.says}</span>
              {one.part !== undefined && <progress value={one.part} aria-hidden="true" />}
            </div>
            {(one.file || one.task || one.lyrics) && (
              <button aria-label={`${one.waits ? "Quitar" : "Detener"} ${one.name}`} title={one.waits ? "Quitar de la cola" : "Detener"} onClick={() => drop(one)}>
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
              </button>
            )}
          </li>
        ))}
      </ul>
      {shown.length < items.length ? <button onClick={() => setAll(true)}>Ver las {items.length - shown.length} que faltan</button>
        : all && waiting > FEW + 1 && <button onClick={() => setAll(false)}>Ver menos</button>}
      {files > 0 && <p className="note">Deja esta página abierta hasta que termine. Si la cierras, las que esperan para añadirse se quedan fuera.</p>}
    </section>
  );
}
