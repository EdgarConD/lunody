import { useEffect, useState } from "react";
import { Badge } from "./Badge";
import { Bunny, moodFor } from "./Bunny";
import { plural, tr } from "./translate";
import type { Item } from "./work";

const FEW = 3; // songs that wait, shown without asking for all
interface Props { items: Item[]; cancel: (item: Item) => void; cancelFiles: () => void }

/** The songs the app is working on, and the ones that wait for their turn. */
export function WorkList({ items, cancel: end, cancelFiles }: Props) {
  const [all, setAll] = useState(false);
  const [cancelled, setCancelled] = useState<string[]>([]); // their buttons, off until they leave the list
  const here = items.map((one) => one.id).join("\n");
  useEffect(() => { setCancelled((before) => before.filter((id) => here.split("\n").includes(id))); }, [here]);
  function cancel(item: Item) {
    setCancelled((before) => [...before, item.id]);
    end(item);
  }
  if (!items.length) return null;
  const going = items.filter((one) => !one.waits).length;
  const waiting = items.length - going;
  const files = items.filter((one) => one.file).length;
  const shown = all || waiting <= FEW + 1 ? items : items.slice(0, going + FEW);
  return (
    <section className="work" aria-label={tr("En proceso")}>
      <header>
        <h2>{tr("En proceso")}</h2>
        <p role="status">{[going && tr("{n} en marcha", { n: going }), waiting && tr("{n} en espera", { n: waiting })].filter(Boolean).join(tr(", "))}</p>
        {files > 1 && <button onClick={cancelFiles}>{tr("Cancelar las {n} por añadir", { n: files })}</button>}
      </header>
      <ul>
        {shown.map((one) => (
          <li key={one.id} className={one.waits ? "waits" : ""}>
            {one.waits ? <Badge kind={one.kind} state="none" /> : <Bunny hops mood={moodFor(one)} instead={<Badge kind={one.kind} state="working" />} />}
            <div>
              <b>{one.song ? <a href={`#${one.song}`}>{one.name}</a> : one.name}</b>
              <span>{one.says}</span>
              {one.part !== undefined && <progress value={one.part} aria-hidden="true" />}
            </div>
            {(one.file || one.task || one.lyrics || one.sending) && (
              <button aria-label={tr("Cancelar {song}", { song: one.name })} disabled={cancelled.includes(one.id)} onClick={() => cancel(one)}>{tr("Cancelar")}</button>
            )}
          </li>
        ))}
      </ul>
      {shown.length < items.length ? <button onClick={() => setAll(true)}>{plural(items.length - shown.length, "Ver la que falta", "Ver las {n} que faltan")}</button>
        : all && waiting > FEW + 1 && <button onClick={() => setAll(false)}>{tr("Ver menos")}</button>}
      {files > 0 && <p className="note">{tr("Deja esta página abierta hasta que termine. Si la cierras, las que esperan para añadirse se quedan fuera.")}</p>}
    </section>
  );
}
