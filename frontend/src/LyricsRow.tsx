import { memo, useMemo, useState } from "react";
import { Dialog } from "./Dialog";
import { chordsOver, LANGUAGES, lineAt, progress, sizeOf, textOf, widthOf, wordAt, type Change, type Line } from "./lyrics";
import { useLyrics } from "./useLyrics";

interface Props { songId: string; time: number; duration: number; changes: Change[]; onSeek: (time: number) => void }

/** The line that is sung, with its chords over the words where they change, and the one that follows. */
export function LyricsRow({ songId, time, duration, changes, onSeek }: Props) {
  const { lyrics, error, hear, give } = useLyrics(songId);
  const [editing, setEditing] = useState(false);
  if (!lyrics) return error ? <p className="lyrics" role="alert">{error}</p> : <p className="lyrics" />;

  const { status, lines, missing } = lyrics;
  const paste = <button onClick={() => setEditing(true)}>Pegar la letra</button>;
  const problem = error || (status === "failed" ? lyrics.error : "");
  const at = lines.length ? lineAt(lines, time) : 0;
  return (
    <>
      <div className="lyrics">
        {status === "working" ? <p role="status">{progress(lyrics)}{Boolean(lyrics.part) && <progress value={lyrics.part} aria-hidden="true" />}</p>
          : problem ? <><p role="alert">{problem}</p><button onClick={() => void hear(lyrics.language)}>Reintentar</button>{paste}</>
          : status === "none" ? (
            <>
              <button className="primary" onClick={() => void hear()}>Escribir la letra</button>
              <p>La app la escucha y marca cada palabra. {missing.hear > 0 && `La primera vez descarga ${sizeOf(missing.hear)}; después funciona sin internet.`}</p>
              {paste}
            </>
          )
          : !lines.length ? <><p>{lyrics.source === "heard" ? "No se oye letra en esta canción." : "Esta canción está sin letra."}</p>{paste}</>
          : (
            <>
              <Sung line={lines[at]} until={lines[at + 1]?.[0][0] ?? duration} changes={changes} now={wordAt(lines[at], time)} onSeek={onSeek} />
              <p className="coming" aria-hidden="true">{lines[at + 1] && textOf([lines[at + 1]])}</p>
              <button className="correct" onClick={() => setEditing(true)} aria-label="Corregir la letra" title="Corregir la letra">
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20l1-4.5L16.5 4 20 7.5 8.5 19zM14 6.5l3.5 3.5" /></svg>
              </button>
            </>
          )}
      </div>
      {editing && (
        <EditLyrics text={textOf(lines)} language={lyrics.language} missing={missing} close={() => setEditing(false)}
          give={(text) => { setEditing(false); void give(text); }} hear={(language) => { setEditing(false); void hear(language); }} />
      )}
    </>
  );
}

const Sung = memo(function Sung({ line, until, changes, now, onSeek }: { line: Line; until: number; changes: Change[]; now: number; onSeek: (time: number) => void }) {
  const { over, after } = useMemo(() => chordsOver(line, until, changes), [line, until, changes]);
  return (
    <div className="line" aria-label="Letra" style={{ "--letters": widthOf(line) } as React.CSSProperties}>
      {line.map(([start, , text], i) => (
        <button key={i} tabIndex={-1} className={i === now ? "now" : ""} title="Toca una palabra para ir a ella" onClick={() => onSeek(start)}>
          <b>{over[i].join(" ")}</b>{text}
        </button>
      ))}
      {after.length > 0 && <span><b>{after.join(" ")}</b>{"\u00a0"}</span>}
    </div>
  );
});

interface EditProps {
  text: string; language: string | null; missing: { hear: number; place: number };
  close: () => void; give: (text: string) => void; hear: (language: string | null) => void;
}

function EditLyrics({ text, language, missing, close, give, hear }: EditProps) {
  const [draft, setDraft] = useState(text);
  const [chosen, setChosen] = useState(language ?? "");
  return (
    <Dialog title={text ? "Corregir la letra" : "Pegar la letra"} close={close}>
      <p>Escribe un verso por línea, en el orden en que se cantan y con los estribillos cada vez que suenan. Al guardar, la app busca cuándo se canta cada palabra.
        {missing.place > 0 && ` La primera vez descarga ${sizeOf(missing.place)}.`}</p>
      {/* The keys of the player must not work while someone writes. */}
      <div className="fields words" onKeyDown={(e) => { if (e.key !== "Escape") e.stopPropagation(); }}>
        <textarea aria-label="Letra" rows={12} maxLength={20_000} value={draft} onChange={(e) => setDraft(e.target.value)} spellCheck={false} />
        <div className="confirm">
          <button className="primary" disabled={draft.trim() === text.trim()} onClick={() => give(draft)}>Guardar</button>
          <button onClick={close}>Cancelar</button>
        </div>
        <div className="again">
          <p>{text ? "Si salió en otro idioma, elígelo y la app la escribe otra vez. Reemplaza la letra de arriba." : "O deja que la app la escriba al escuchar la canción."}
            {missing.hear > 0 && ` Descarga ${sizeOf(missing.hear)} una sola vez.`}</p>
          <select aria-label="Idioma de la canción" value={chosen} onChange={(e) => setChosen(e.target.value)}>
            <option value="">Que lo detecte la app</option>
            {LANGUAGES.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
          </select>
          <button onClick={() => hear(chosen || null)}>{text ? "Escribirla otra vez" : "Escribir la letra"}</button>
        </div>
      </div>
    </Dialog>
  );
}
