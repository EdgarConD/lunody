import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { bringBack, changeCover, deleteSong, describeSong, getEarlier, getLyrics, lookedAt, removeCover, type Earlier, type SongSummary } from "./api";
import { Cover } from "./Cover";
import { Dialog } from "./Dialog";
import { shortTitle } from "./library";
import { sizeOf, type Lyrics } from "./lyrics";
import { SongLanguage } from "./LyricsRow";
import { joined, plural, tongue, tr, type Text } from "./translate";
import type { Kind, Part } from "./work";

interface Props { song: SongSummary; close: () => void }
/** `done` runs after the change is saved, to show it. */
interface Changing extends Props { done: () => void }

/** Runs a change, and keeps its error to show it inside the dialog. */
function useChange() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run(change: () => Promise<unknown>, then: () => void) {
    setBusy(true);
    setError("");
    try {
      await change();
      then();
    } catch (reason) {
      setError((reason as Error).message);
      setBusy(false);
    }
  }
  return { busy, run, warning: error && <p className="error" role="alert">{error}</p> };
}

const withCorrected = (count: number) => plural(count, "Con {n} acorde corregido", "Con {n} acordes corregidos");
const handMade = (count: number) => plural(count, "Tienes {n} acorde corregido a mano en esta canción.", "Tienes {n} acordes corregidos a mano en esta canción.");

export function EditDetails({ song, close, done }: Changing) {
  const [title, setTitle] = useState(shortTitle(song));
  const [artist, setArtist] = useState(song.artist);
  const [chosen, setChosen] = useState<{ file: File; url: string } | "none" | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const { busy, run, warning } = useChange();
  const url = chosen && chosen !== "none" ? chosen.url : undefined;
  useEffect(() => () => { if (url) URL.revokeObjectURL(url); }, [url]);

  function save(event: FormEvent) {
    event.preventDefault();
    void run(async () => {
      if (chosen === "none") await removeCover(song.id);
      else if (chosen) await changeCover(song.id, chosen.file);
      if (title.trim() !== shortTitle(song) || artist.trim() !== song.artist) await describeSong(song.id, title, artist);
    }, done);
  }

  const pictured = chosen === "none" ? false : Boolean(chosen || song.cover);
  return (
    <Dialog title={tr("Editar información")} close={close}>
      <form className="details" onSubmit={save}>
        <div className="picture">
          <Cover song={chosen === "none" ? { ...song, cover: 0 } : song} picture={url} />
          <button type="button" onClick={() => input.current?.click()}>{tr(pictured ? "Cambiar portada" : "Elegir portada")}</button>
          {pictured && <button type="button" onClick={() => setChosen("none")}>{tr("Quitar portada")}</button>}
          <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" hidden
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) setChosen({ file, url: URL.createObjectURL(file) });
              e.target.value = "";
            }} />
        </div>
        <div className="fields">
          <label>{tr("Título")}<input value={title} maxLength={200} required onChange={(e) => setTitle(e.target.value)} /></label>
          <label>{tr("Artista")}<input value={artist} maxLength={200} onChange={(e) => setArtist(e.target.value)} /></label>
          {warning}
          <div className="confirm">
            <button className="primary" disabled={busy || !title.trim()}>{tr("Guardar")}</button>
            <button type="button" onClick={close}>{tr("Cancelar")}</button>
          </div>
        </div>
      </form>
    </Dialog>
  );
}

/** What to find again in a song, and in what language it is sung if it is known. */
export interface Again { parts: Kind[]; language: string | null }

/** Each part can be found again on its own, because each one replaces something else. */
export function ChooseRedetect({ song, parts, close, start }: Props & { parts: Part[]; start: (again: Again) => void }) {
  const [chosen, setChosen] = useState<Kind[]>([]);
  const [lyrics, setLyrics] = useState<Lyrics | null>(null);
  const [language, setLanguage] = useState("");
  useEffect(() => {
    getLyrics(song.id).then((found) => { setLyrics(found); setLanguage(found.language ?? ""); }, () => undefined);
  }, [song.id]);
  const missing = lyrics ? lyrics.models.placer.missing + lyrics.models.writer.missing : 0;
  const replaced = tr(song.corrected ? "La hoja nueva los reemplaza, junto con tus cambios de compases, de tonalidad y de la versión jazz."
    : song.corrected === 0 ? "La hoja nueva reemplaza a la actual, junto con tus cambios de compases, de tonalidad y de la versión jazz."
      : "Si corregiste acordes, la hoja nueva los reemplaza, junto con tus cambios de compases, de tonalidad y de la versión jazz.");
  const about: Record<Kind, [name: Text, time: Text, what: ReactNode]> = {
    chords: ["Acordes", "alrededor de 1 minuto", <>{song.corrected ? <><strong>{handMade(song.corrected)}</strong>{tr(" ")}</> : null}{replaced}</>],
    voice: ["Voz", "unos segundos", tr(song.voice === "none" ? "Todavía no se ha sacado qué nota canta en cada momento." : "Vuelve a escuchar qué nota canta en cada momento.")],
    lyrics: ["Letra", "de 1 a 3 minutos", joined(
      tr(song.lyrics === "written" ? "La app la escribe otra vez y reemplaza la que pusiste o corregiste." : song.lyrics === "heard" ? "La app la escribe otra vez." : "La app la escribe al escuchar la voz."),
      missing > 0 ? tr("Usa unos 3 GB de memoria mientras trabaja y antes descarga {size}, una sola vez.", { size: sizeOf(missing) }) : tr("Usa unos 3 GB de memoria mientras trabaja."),
    )],
  };
  return (
    <Dialog title={tr("¿Qué quieres volver a detectar?")} close={close}>
      <p className="about">{shortTitle(song)}</p>
      <div className="wants">
        {parts.map(({ kind, state }) => {
          const [name, time, what] = about[kind];
          const busy = state === "working";
          return (
            <label key={kind}>
              <input type="checkbox" checked={chosen.includes(kind)} disabled={busy} onChange={(e) => setChosen(e.target.checked ? [...chosen, kind] : chosen.filter((one) => one !== kind))} />
              <b>{tr(name)}</b><span>{tr(busy ? "En proceso" : time)}</span>
              <small>{what}</small>
            </label>
          );
        })}
      </div>
      {chosen.includes("lyrics") && <SongLanguage chosen={language} choose={setLanguage} />}
      <p className="note">{joined(
        tr("La hoja y la letra que tienes ahora se guardan. Para recuperarlas, elige \"Versiones anteriores\" en este mismo menú."),
        tr("Vale la pena si añadiste la canción con una versión anterior de Lunody; si no, los acordes y la voz saldrán iguales."),
      )}</p>
      <div className="confirm">
        <button className="primary" disabled={!chosen.length} onClick={() => start({ parts: chosen, language: language || null })}>{tr("Volver a detectar")}</button>
        <button data-safe onClick={close}>{tr("Cancelar")}</button>
      </div>
    </Dialog>
  );
}

const moments = () => new Intl.DateTimeFormat(tongue(), { day: "numeric", month: "long", hour: "numeric", minute: "2-digit" });

export function EarlierVersions({ song, close, done }: Changing) {
  const [versions, setVersions] = useState<Earlier[] | null>(null);
  const { busy, run, warning } = useChange();
  const { run: load, warning: missing } = useChange();
  useEffect(() => { void load(() => getEarlier(song.id).then(setVersions), () => undefined); }, [song.id]);
  const [crossed] = useState(song.crossed > 0);
  useEffect(() => { if (crossed && versions) lookedAt(song.id).catch(() => undefined); }, [crossed, versions, song.id]);
  const leave = crossed ? done : close;
  return (
    <Dialog title={tr("Versiones anteriores")} close={leave}>
      <p className="about">{shortTitle(song)}</p>
      {crossed && <p>{tr("Esta canción se corrigió en dos computadoras antes de que la nube las pusiera al día. Quedó la que llegó al final, y la otra está aquí completa.")}</p>}
      <p>{tr("Son las hojas y las letras que tenías cada vez que se reemplazaron. Al recuperar una, la actual pasa a esta lista.")}</p>
      <ul className="versions-kept">
        {versions?.map(({ moment, corrected, crossed, words }) => (
          <li key={moment}>
            <span><b>{tr(crossed ? "Corregida a la vez, el {date}" : "Hasta el {date}", { date: moments().format(moment) })}</b>{words ? tr("Solo la letra") : corrected === null ? "" : corrected ? withCorrected(corrected) : tr("Sin acordes corregidos")}</span>
            <button disabled={busy} onClick={() => void run(() => bringBack(song.id, moment), done)}>{tr("Recuperar")}</button>
          </li>
        ))}
      </ul>
      {warning || missing}
      <div className="confirm"><button onClick={leave}>{tr("Cerrar")}</button></div>
    </Dialog>
  );
}

export function ConfirmDelete({ song, close, done, shared }: Changing & { shared: boolean }) {
  const { busy, run, warning } = useChange();
  return (
    <Dialog title={tr("Borrar la canción")} close={close}>
      <p className="about">{shortTitle(song)}</p>
      <p>{joined(
        tr(song.earlier ? "Se borran sus acordes, sus versiones anteriores y la copia de la grabación que guarda Lunody." : "Se borran sus acordes y la copia de la grabación que guarda Lunody."),
        song.corrected ? handMade(song.corrected) : null,
        shared && tr("Desaparece también en las otras computadoras que usan la misma carpeta."),
        tr("No se puede deshacer."),
      )}</p>
      <p>{tr("El archivo que abriste para añadirla sigue donde estaba.")}</p>
      {warning}
      <div className="confirm">
        <button className="danger" disabled={busy} onClick={() => void run(() => deleteSong(song.id), done)}>{tr("Borrar canción")}</button>
        <button data-safe onClick={close}>{tr("Conservar")}</button>
      </div>
    </Dialog>
  );
}
