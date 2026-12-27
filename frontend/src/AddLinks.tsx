import { useState, type FormEvent } from "react";
import { linksIn, type Adding } from "./adding";
import { Dialog } from "./Dialog";
import { mayReport } from "./reporting";
import { plural, tr } from "./translate";

/** `start` are the links that failed last time, to correct them. */
export function AddLinks({ start, add, close }: { start: string[]; add: (links: string[]) => void; close: () => void }) {
  const [text, setText] = useState(start.join("\n"));
  const links = linksIn(text);
  function send(event: FormEvent) {
    event.preventDefault();
    if (links.length) add(links);
  }
  return (
    <Dialog title={tr("Añadir desde un enlace")} close={close}>
      <form className="fields" onSubmit={send}>
        <label>{tr("Enlaces, uno por línea")}
          <textarea data-safe rows={3} value={text} inputMode="url" autoCapitalize="none" autoCorrect="off" spellCheck={false} placeholder={tr("https://…/cancion.mp3")}
            onChange={(e) => setText(e.target.value)} />
        </label>
        <p>{tr("Tiene que llevar directo a un archivo de audio o video, como el del botón de descarga de una página.")}</p>
        <p>{tr("Los de YouTube, Bilibili, Spotify y SoundCloud no sirven: sus reglas no permiten que otros programas descarguen su música.")}</p>
        <div className="confirm">
          <button className="primary" disabled={!links.length}>{links.length > 1 ? tr("Añadir {n} canciones", { n: links.length }) : tr("Añadir")}</button>
          <button type="button" onClick={close}>{tr("Cancelar")}</button>
        </div>
      </form>
    </Dialog>
  );
}

/** How it went, once there is something to tell. What failed shows right away, because a long batch may still be going. */
export function Added({ result, close, report }: { result: Adding; close: () => void; report: (about: string) => void }) {
  const { now, added, refused, known, halted } = result;
  const told = now ? [] : [added.length && plural(added.length, "{n} canción añadida.", "{n} canciones añadidas."), known && plural(known, "{n} canción ya estaba.", "{n} canciones ya estaban.")].filter(Boolean);
  if (!told.length && !refused.length && !halted) return null;
  const unknown = refused.find((one) => mayReport(one.reason));
  return (
    <div className="added">
      <div role="status">
        {told.length > 0 && <p>{told.join(tr(" "))}</p>}
        {halted && <p className="error">{halted}</p>}
        {refused.length > 0 && (
          <ul>{refused.map((one, i) => <li key={i}><b>{one.name}</b> {one.reason}</li>)}</ul>
        )}
        {unknown && <button onClick={() => report(unknown.reason)}>{tr("Reportar un problema")}</button>}
      </div>
      {!now && <button onClick={close}>{tr("Entendido")}</button>}
    </div>
  );
}
