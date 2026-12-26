import { useEffect, useRef } from "react";
import { getExport, type SongSummary } from "./api";
import { Cover } from "./Cover";
import { clock, shortTitle } from "./library";
import { Menu } from "./Menu";
import { keyName } from "./music";

export type Action = "details" | "redetect" | "earlier" | "delete";
interface Props { song: SongSummary; fresh: boolean; ask: (action: Action) => void; fail: (message: string) => void }

async function download(song: SongSummary, format: "pdf" | "text") {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(await getExport(song.id, format, "original"));
  link.download = `${song.title.replace(/[\\/:*?"<>|]/g, "_")} - acordes.${format === "pdf" ? "pdf" : "txt"}`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
}

/** What can be done with a song without opening it. */
function Actions({ song, pick }: { song: SongSummary; pick: (action: Action | "pdf" | "text") => void }) {
  const list = useRef<HTMLDivElement>(null);
  useEffect(() => { list.current?.scrollIntoView({ block: "nearest" }); }, []); // the last row opens below the edge of the screen
  return (
    <div className="actions" ref={list}>
      <button onClick={() => pick("pdf")}>Exportar PDF</button>
      <button onClick={() => pick("text")}>Exportar texto</button>
      <button onClick={() => pick("details")}>Editar información</button>
      <button onClick={() => pick("redetect")}>Volver a detectar</button>
      {song.earlier > 0 && <button onClick={() => pick("earlier")}>Versiones anteriores</button>}
      <button className="danger" onClick={() => pick("delete")}>Borrar</button>
    </div>
  );
}

export function SongCard({ song, fresh, ask, fail }: Props) {
  const title = shortTitle(song);
  return (
    <li className={`card${song.listening ? " listening" : ""}`}>
      <div className="frame">
        <Cover song={song} />
        {song.listening && <div className="staff" aria-hidden="true"><i /><i /><i /><i /></div>}
      </div>
      <h3 title={song.title}>{song.listening ? title : <a href={`#${song.id}`}>{title}</a>}</h3>
      {!song.listening && (
        <Menu label={`Opciones de ${title}`} className="more"
          icon={<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="5" r="2" /><circle cx="12" cy="12" r="2" /><circle cx="12" cy="19" r="2" /></svg>}>
          {(close) => (
            <Actions song={song} pick={(action) => {
              close();
              if (action === "pdf" || action === "text") download(song, action).catch((reason: Error) => fail(reason.message));
              else ask(action);
            }} />
          )}
        </Menu>
      )}
      {song.listening ? <p role="status">Buscando otra vez sus acordes</p> : (
        <>
          {song.artist && <p className="artist">{song.artist}</p>}
          <p className="data"><span className="key">{keyName(song.key)}</span><span className="tempo">{song.tempo} bpm</span><span className="duration">{clock(song.duration)}</span></p>
          {fresh && <p className="fresh" role="status">Acordes nuevos. <button onClick={() => ask("earlier")}>Ver los de antes</button></p>}
        </>
      )}
    </li>
  );
}
