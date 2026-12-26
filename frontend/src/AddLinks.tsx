import { useState, type FormEvent } from "react";
import { linksIn, type Adding } from "./adding";
import { Dialog } from "./Dialog";

/** `start` are the links that failed last time, to correct them. */
export function AddLinks({ start, add, close }: { start: string[]; add: (links: string[]) => void; close: () => void }) {
  const [text, setText] = useState(start.join("\n"));
  const links = linksIn(text);
  function send(event: FormEvent) {
    event.preventDefault();
    if (links.length) add(links);
  }
  return (
    <Dialog title="Añadir desde un enlace" close={close}>
      <form className="fields" onSubmit={send}>
        <label>Enlaces, uno por línea
          <textarea data-safe rows={3} value={text} inputMode="url" autoCapitalize="none" autoCorrect="off" spellCheck={false} placeholder="https://…/cancion.mp3"
            onChange={(e) => setText(e.target.value)} />
        </label>
        <p>Tiene que llevar directo a un archivo de audio o video, como el del botón de descarga de una página.</p>
        <p>Los de YouTube, Bilibili, Spotify y SoundCloud no sirven: sus reglas no permiten que otros programas descarguen su música.</p>
        <div className="confirm">
          <button className="primary" disabled={!links.length}>{links.length > 1 ? `Añadir ${links.length} canciones` : "Añadir"}</button>
          <button type="button" onClick={close}>Cancelar</button>
        </div>
      </form>
    </Dialog>
  );
}

const songs = (count: number, one: string, many: string) => (count === 1 ? `1 canción ${one}` : `${count} canciones ${many}`);

/** How it went, once there is something to tell. What failed shows right away, because a long batch may still be going. */
export function Added({ result, close }: { result: Adding; close: () => void }) {
  const { now, added, refused, known, halted } = result;
  const told = now ? [] : [added.length && songs(added.length, "añadida", "añadidas"), known && songs(known, "ya estaba", "ya estaban")].filter(Boolean);
  if (!told.length && !refused.length && !halted) return null;
  return (
    <div className="added">
      <div role="status">
        {told.length > 0 && <p>{told.join(". ")}.</p>}
        {halted && <p className="error">{halted}</p>}
        {refused.length > 0 && (
          <ul>{refused.map((one, i) => <li key={i}><b>{one.name}</b> {one.reason}</li>)}</ul>
        )}
      </div>
      {!now && <button onClick={close}>Entendido</button>}
    </div>
  );
}
