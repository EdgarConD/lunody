import { useEffect, useRef, type ReactNode } from "react";
import { getExport, type SongSummary } from "./api";
import { Badge } from "./Badge";
import { Bunny } from "./Bunny";
import { Cover } from "./Cover";
import { clock, shortTitle } from "./library";
import { Menu } from "./Menu";
import { keyName } from "./music";
import { tr, type Text } from "./translate";
import { RANK } from "./turn";
import { singsWords, type Part } from "./work";

export type Action = "details" | "redetect" | "earlier" | "delete";
interface Props { song: SongSummary; parts: Part[]; fresh: boolean;
  /** It has just been analysed, and the rabbit hops over its cover once. */
  hops: boolean;
  ask: (action: Action) => void; fail: (message: string) => void }

type Export = "pdf" | "sung" | "text"; // `sung` is the PDF with the lyrics
const NAMES: Record<Export, [name: Text, ending: string]> = { pdf: ["acordes", "pdf"], sung: ["acordes y letra", "pdf"], text: ["acordes", "txt"] };

async function download(song: SongSummary, what: Export) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(await getExport(song.id, what === "text" ? "text" : "pdf", "original", what === "sung"));
  const [name, ending] = NAMES[what];
  link.download = `${song.title.replace(/[\\/:*?"<>|]/g, "_")} - ${tr(name)}.${ending}`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
}

/** What a menu of the last row shows opens below the edge of the screen, so the page moves to it. */
function InSight({ className, children }: { className: string; children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => { box.current?.scrollIntoView({ block: "nearest" }); }, []);
  return <div className={className} ref={box}>{children}</div>;
}

/** What can be done with a song without opening it. */
function Actions({ song, pick }: { song: SongSummary; pick: (action: Action | Export) => void }) {
  return (
    <InSight className="actions">
      <button onClick={() => pick("pdf")}>{tr("Exportar PDF")}</button>
      <button disabled={!singsWords(song)} onClick={() => pick("sung")}>{tr("Exportar PDF con letra")}{!singsWords(song) && <small>{tr("Todavía no tiene letra")}</small>}</button>
      <button onClick={() => pick("text")}>{tr("Exportar texto")}</button>
      <button onClick={() => pick("details")}>{tr("Editar información")}</button>
      <button onClick={() => pick("redetect")}>{tr("Volver a detectar")}</button>
      {song.earlier > 0 && <button onClick={() => pick("earlier")}>{tr("Versiones anteriores")}</button>}
      <button className="danger" onClick={() => pick("delete")}>{tr("Borrar")}</button>
    </InSight>
  );
}

/** What is ready of the song, at a glance. Touching it says it in words. */
function Ready({ title, parts }: { title: string; parts: Part[] }) {
  return (
    <Menu label={tr("Qué está listo de {song}: {parts}", { song: title, parts: parts.filter((one) => one.state === "ready").map((one) => one.name.toLowerCase()).join(tr(", ")) || tr("nada") })} className="ready-parts"
      icon={parts.map(({ kind, state }) => <Badge key={kind} kind={kind} state={state} />)}>
      {() => (
        <InSight className="parts">
          {parts.map(({ kind, name, state, says }) => <p key={kind}><Badge kind={kind} state={state} /><span><b>{name}</b>{says}</span></p>)}
        </InSight>
      )}
    </Menu>
  );
}

export function SongCard({ song, parts, fresh, hops, ask, fail }: Props) {
  const title = shortTitle(song);
  return (
    <li className={`card${song.listening ? " listening" : ""}`} data-song={song.id}>
      <div className="frame">
        <Cover song={song} />
        {song.listening && <div className="staff" aria-hidden="true"><i /><i /><i /><i /></div>}
        {hops && <Bunny mood="hops" rank={RANK.card} />}
      </div>
      <h3 title={song.title}>{song.listening ? title : <a href={`#${song.id}`}>{title}</a>}</h3>
      {!song.listening && (
        <Menu label={tr("Opciones de {song}", { song: title })} className="more"
          icon={<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="5" r="2" /><circle cx="12" cy="12" r="2" /><circle cx="12" cy="19" r="2" /></svg>}>
          {(close) => (
            <Actions song={song} pick={(action) => {
              close();
              if (action === "pdf" || action === "sung" || action === "text") download(song, action).catch((reason: Error) => fail(reason.message));
              else ask(action);
            }} />
          )}
        </Menu>
      )}
      {song.listening ? <p role="status">{parts[0].state === "working" ? parts[0].says : tr("Buscando otra vez sus acordes")}</p> : (
        <>
          {song.artist && <p className="artist">{song.artist}</p>}
          <p className="data"><span className="key">{keyName(song.key)}</span><span className="tempo">{song.tempo} bpm</span><span className="duration">{clock(song.duration)}</span></p>
          <Ready title={title} parts={parts} />
          {song.lacks > 0 && <p className="fresh">{tr("Su archivo llegó incompleto o dañado: faltan {time} de canción.", { time: clock(song.lacks) })}</p>}
          {song.away && <p className="fresh cloud">{tr("En la nube. Se descarga al abrirla.")}</p>}
          {!fresh && song.crossed > 0 && <p className="fresh" role="status">{tr("Se corrigió en dos computadoras.")} <button onClick={() => ask("earlier")}>{tr("Ver la otra versión")}</button></p>}
          {fresh && <p className="fresh" role="status">{tr("Acordes nuevos.")} <button onClick={() => ask("earlier")}>{tr("Ver los de antes")}</button></p>}
        </>
      )}
    </li>
  );
}
