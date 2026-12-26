import { useEffect, useRef, useState } from "react";
import { addSong, deleteSong, getAddresses, listSongs, type SongSummary } from "./api";
import { Appearance } from "./Appearance";
import { keyName } from "./music";

export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

export function Home({ notice }: { notice: string }) {
  const [songs, setSongs] = useState<SongSummary[]>([]);
  const [working, setWorking] = useState("");
  const [error, setError] = useState("");
  const [over, setOver] = useState(false);
  const [addresses, setAddresses] = useState<string[]>([]);
  const [removing, setRemoving] = useState("");
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => { getAddresses().then(setAddresses, () => undefined); }, []);
  useEffect(() => { listSongs().then(setSongs, (reason: Error) => setError(reason.message)); }, []);

  async function open(file: File | undefined) {
    if (!file || working) return;
    setError("");
    setWorking(file.name);
    try {
      location.hash = (await addSong(file)).id;
    } catch (reason) {
      setError((reason as Error).message);
    }
    setWorking("");
  }

  async function remove(id: string) {
    try {
      await deleteSong(id);
      setSongs((all) => all.filter((s) => s.id !== id));
    } catch (reason) {
      setError((reason as Error).message);
    }
    setRemoving("");
  }

  return (
    <main className="home">
      <section className="open">
        <div className="brand"><p>Chord Maker</p><Appearance /></div>
        <h1>Abre una canción y toca sus acordes</h1>
        <div
          className={`drop${over ? " over" : ""}${working ? " working" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); void open(e.dataTransfer.files[0]); }}
        >
          <div className="staff" aria-hidden="true"><i /><i /><i /><i /></div>
          {working ? (
            <p role="status">Buscando los acordes de {working}. Suele tardar menos de un minuto.</p>
          ) : (
            <>
              <button className="primary" onClick={() => input.current?.click()}>Elegir audio o video</button>
              <p>o suelta el archivo aquí</p>
            </>
          )}
          <input ref={input} type="file" accept="audio/*,video/*,.mkv,.flac,.opus" hidden
            onChange={(e) => { void open(e.target.files?.[0]); e.target.value = ""; }} />
        </div>
        {addresses.length > 0 && <p className="network">En el iPad, con el mismo wifi, abre <b>{addresses.join(" o ")}</b></p>}
        {(error || notice) && <p className="error" role="alert">{error || notice}</p>}
      </section>
      {songs.length > 0 && (
        <section className="library">
          <h2>Tus canciones</h2>
          <ul>
            {songs.map((s) => (
              <li key={s.id}>
                <a href={`#${s.id}`}>{s.title}</a>
                <span>{keyName(s.key)}</span>
                <span>{clock(s.duration)}</span>
                {removing === s.id ? (
                  <span className="confirm">
                    <button className="danger" onClick={() => void remove(s.id)}>Borrar con sus correcciones</button>
                    <button onClick={() => setRemoving("")}>Conservar</button>
                  </span>
                ) : (
                  <button onClick={() => setRemoving(s.id)} aria-label={`Borrar ${s.title}`}>Borrar</button>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}
