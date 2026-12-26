import { useEffect, useRef, useState, type FormEvent } from "react";
import { bringBack, changeCover, deleteSong, describeSong, getEarlier, removeCover, type Earlier, type SongSummary } from "./api";
import { Cover } from "./Cover";
import { Dialog } from "./Dialog";
import { shortTitle } from "./library";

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

const chordsCorrected = (count: number) => (count === 1 ? "1 acorde corregido" : `${count} acordes corregidos`);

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
    <Dialog title="Editar información" close={close}>
      <form className="details" onSubmit={save}>
        <div className="picture">
          <Cover song={chosen === "none" ? { ...song, cover: 0 } : song} picture={url} />
          <button type="button" onClick={() => input.current?.click()}>{pictured ? "Cambiar portada" : "Elegir portada"}</button>
          {pictured && <button type="button" onClick={() => setChosen("none")}>Quitar portada</button>}
          <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" hidden
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) setChosen({ file, url: URL.createObjectURL(file) });
              e.target.value = "";
            }} />
        </div>
        <div className="fields">
          <label>Título<input value={title} maxLength={200} required onChange={(e) => setTitle(e.target.value)} /></label>
          <label>Artista<input value={artist} maxLength={200} onChange={(e) => setArtist(e.target.value)} /></label>
          {warning}
          <div className="confirm">
            <button className="primary" disabled={busy || !title.trim()}>Guardar</button>
            <button type="button" onClick={close}>Cancelar</button>
          </div>
        </div>
      </form>
    </Dialog>
  );
}

export function ConfirmRedetect({ song, close, start }: Props & { start: () => void }) {
  return (
    <Dialog title="Volver a detectar los acordes" close={close}>
      <p className="about">{shortTitle(song)}</p>
      <p>
        {song.corrected ? <><strong>Tienes {chordsCorrected(song.corrected)} a mano en esta canción.</strong> La hoja nueva los reemplaza, </>
          : song.corrected === 0 ? "La hoja nueva reemplaza a la actual, " : "Si corregiste acordes, la hoja nueva los reemplaza, "}
        junto con tus cambios de compases, de tonalidad y de la versión jazz.
      </p>
      <p>La hoja que tienes ahora se guarda completa. Para recuperarla, elige "Versiones anteriores" en este mismo menú.</p>
      <p>Tarda más o menos lo mismo que añadir la canción. Vale la pena si la añadiste con una versión anterior de Chord Maker; si no, saldrán los mismos acordes que detectó la primera vez.</p>
      <div className="confirm">
        <button className="primary" onClick={start}>Guardar la actual y detectar</button>
        <button data-safe onClick={close}>Cancelar</button>
      </div>
    </Dialog>
  );
}

const moments = new Intl.DateTimeFormat("es", { day: "numeric", month: "long", hour: "numeric", minute: "2-digit" });

export function EarlierVersions({ song, close, done }: Changing) {
  const [versions, setVersions] = useState<Earlier[] | null>(null);
  const { busy, run, warning } = useChange();
  const { run: load, warning: missing } = useChange();
  useEffect(() => { void load(() => getEarlier(song.id).then(setVersions), () => undefined); }, [song.id]);
  return (
    <Dialog title="Versiones anteriores" close={close}>
      <p className="about">{shortTitle(song)}</p>
      <p>Son las hojas que tenías cada vez que se reemplazaron los acordes. Al recuperar una, la actual pasa a esta lista.</p>
      <ul className="versions-kept">
        {versions?.map(({ moment, corrected }) => (
          <li key={moment}>
            <span><b>Hasta el {moments.format(moment)}</b>{corrected === null ? "" : corrected ? `Con ${chordsCorrected(corrected)}` : "Sin acordes corregidos"}</span>
            <button disabled={busy} onClick={() => void run(() => bringBack(song.id, moment), done)}>Recuperar</button>
          </li>
        ))}
      </ul>
      {warning || missing}
      <div className="confirm"><button onClick={close}>Cerrar</button></div>
    </Dialog>
  );
}

export function ConfirmDelete({ song, close, done }: Changing) {
  const { busy, run, warning } = useChange();
  return (
    <Dialog title="Borrar la canción" close={close}>
      <p className="about">{shortTitle(song)}</p>
      <p>
        Se borran sus acordes{song.corrected ? `, con ${chordsCorrected(song.corrected)} a mano` : ""}, {song.earlier ? "sus versiones anteriores " : ""}y la copia
        de la grabación que guarda Chord Maker. No se puede deshacer.
      </p>
      <p>El archivo que abriste para añadirla sigue donde estaba.</p>
      {warning}
      <div className="confirm">
        <button className="danger" disabled={busy} onClick={() => void run(() => deleteSong(song.id), done)}>Borrar canción</button>
        <button data-safe onClick={close}>Conservar</button>
      </div>
    </Dialog>
  );
}
