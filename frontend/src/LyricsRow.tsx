import { memo, useMemo, useState, type ReactNode } from "react";
import { Dialog } from "./Dialog";
import { chordsOver, counted, LANGUAGES, lineAt, progress, room, sizeOf, textOf, voiceAfter, wave, widthOf, wordAt, type Change, type Line, type Lyrics } from "./lyrics";
import type { LyricsDesk } from "./useLyrics";

/** How the lyrics are coming, while there is something to tell. Once they are there, each view writes them in its own way. */
export function LyricsState({ desk }: { desk: LyricsDesk }) {
  const { lyrics, error, stop, retry } = desk;
  const status = lyrics?.status;
  const problem = error || (status === "failed" ? lyrics?.error : "");
  if (problem) return <><p role="alert">{problem}</p><button onClick={retry}>Reintentar</button>{lyrics && <button onClick={stop}>Cerrar</button>}</>;
  if (!lyrics || status !== "working") return null;
  return (
    <>
      <p role="status">{progress(lyrics)}{Boolean(lyrics.part) && <progress value={lyrics.part} aria-hidden="true" />}</p>
      <button disabled={lyrics.step === "stopping"} onClick={stop}>Detener</button>
    </>
  );
}

/** The state of the lyrics in the header. It takes no room when there is nothing to tell. */
export function LyricsRow({ desk }: { desk: LyricsDesk }) {
  const { lyrics, error, setDialog } = desk;
  const empty = lyrics?.status === "ready" && !lyrics.lines.length && lyrics.source === "heard";
  if (!desk.shown || !(error || lyrics?.status === "failed" || lyrics?.status === "working" || empty)) return null;
  return (
    <div className="lyrics">
      {empty && !error ? <><p>No se oye letra en esta canción.</p><button onClick={() => setDialog("write")}>Pegar la letra</button></> : <LyricsState desk={desk} />}
    </div>
  );
}

interface LineProps { lines: Line[]; time: number; duration: number; beats: number[]; changes: Change[]; onSeek: (time: number) => void }

/** In the header of the sheet, the line that is sung, with its chords over the words where they change, and the one that follows. */
export function LyricsLine({ lines, time, duration, beats, changes, onSeek }: LineProps) {
  const voice = voiceAfter(lines, time, duration);
  const at = lineAt(lines, time);
  const count = voice === null ? -1 : counted(beats, voice, time);
  return (
    <div className="lyrics lined">
      {voice !== Infinity && (
        <Sung line={lines[at]} until={lines[at + 1]?.[0][0] ?? duration} changes={changes} now={wordAt(lines[at], time)} waits={voice !== null && count < 0} onSeek={onSeek} />
      )}
      {voice === null ? <p className="coming" aria-hidden="true">{lines[at + 1] && textOf([lines[at + 1]])}</p> : <Wave beats={beats} time={time} count={count} />}
    </div>
  );
}

interface SungProps { line: Line; until: number; changes: Change[]; now: number; waits: boolean; onSeek: (time: number) => void }

const Sung = memo(function Sung({ line, until, changes, now, waits, onSeek }: SungProps) {
  const { over, after } = useMemo(() => chordsOver(line, until, changes), [line, until, changes]);
  return (
    <div className={`line${waits ? " waits" : ""}`} aria-label="Letra" style={{ "--letters": widthOf(line) } as React.CSSProperties}>
      {line.map(([start, , text], i) => (
        <button key={i} tabIndex={-1} className={i === now ? "now" : ""} title="Toca una palabra para ir a ella" onClick={() => onSeek(start)}>
          <b className={i + 1 < line.length && !over[i + 1].length ? "loose" : ""}>{over[i].join(" ")}</b>{text}
        </button>
      ))}
      {after.length > 0 && <span><b>{after.join(" ")}</b>{"\u00a0"}</span>}
    </div>
  );
});

export const LyricsDialogs = ({ desk }: { desk: LyricsDesk }) => (
  <>
    {desk.lyrics && desk.dialog === "choose" && <ChooseLyrics lyrics={desk.lyrics} desk={desk} />}
    {desk.lyrics && desk.dialog === "write" && <WriteLyrics lyrics={desk.lyrics} desk={desk} />}
  </>
);

/** In an instrumental part it goes with the beat. The last beats before the voice fill it one by one: `count` is how many, or -1 before them. */
export const Wave = ({ beats, time, count }: { beats: number[]; time: number; count: number }) => (
  <span className="wave" role="img" aria-label="Parte instrumental">
    {wave(beats, time).map((height, i) => <i key={i} className={i < count ? "on" : ""} style={{ "--height": count < 0 ? height : i < count ? 1 : 0 } as React.CSSProperties} />)}
  </span>
);

/** The part of the menu of the song about its lyrics. `children` is how the view of now shows them. */
export function LyricsOptions({ desk, close, children }: { desk: LyricsDesk; close: () => void; children: ReactNode }) {
  const { lyrics, shown, setShown, always, setAlways, setDialog } = desk;
  const some = Boolean(lyrics?.lines.length);
  const able = lyrics && !lyrics.models.placer.missing && !lyrics.models.writer.missing;
  return (
    <section>
      <h3>Letra</h3>
      <button disabled={!lyrics || lyrics.status === "working"} onClick={() => { close(); setDialog(some ? "write" : "choose"); }}>{some ? "Corregir la letra" : "Obtener la letra"}</button>
      {(some || !shown) && (
        <label className="check">
          <input type="checkbox" checked={shown} onChange={(e) => setShown(e.target.checked)} />
          Ver la letra
        </label>
      )}
      {some && shown && children}
      {(able || always) && (
        <label className="check">
          <input type="checkbox" checked={always} onChange={(e) => setAlways(e.target.checked)} />
          Escribirla sola en cada canción que abra (usa unos 3 GB de memoria)
        </label>
      )}
    </section>
  );
}

function Language({ chosen, choose }: { chosen: string; choose: (code: string) => void }) {
  return (
    <select aria-label="Idioma de la canción" value={chosen} onChange={(e) => choose(e.target.value)}>
      <option value="">Que detecte el idioma</option>
      {LANGUAGES.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
    </select>
  );
}

interface DialogProps { lyrics: Lyrics; desk: LyricsDesk }

/** The two ways to have lyrics, with what each one takes from the computer before anything is downloaded. */
function ChooseLyrics({ lyrics, desk }: DialogProps) {
  const { placer, writer } = lyrics.models;
  const [chosen, setChosen] = useState("");
  return (
    <Dialog title="Obtener la letra" close={() => desk.setDialog(null)}>
      <p>Es opcional. Los acordes y las notas de la voz funcionan igual sin ella.</p>
      <div className="ways">
        <section>
          <h3>Que la app la escriba</h3>
          <p>Escucha la voz y escribe lo que se canta. Puede fallar algunas palabras, que luego corriges.</p>
          <Takes disk={room(placer, writer)} memory="unos 3 GB" time="de 1 a 3 minutos" />
          <Language chosen={chosen} choose={setChosen} />
          <button className="primary" onClick={() => desk.hear(chosen || null)}>Escribir la letra</button>
        </section>
        <section>
          <h3>Pegar la tuya</h3>
          <p>Tú pones el texto y la app busca cuándo se canta cada palabra. Queda más exacta.</p>
          <Takes disk={room(placer)} memory="unos 2 GB" time="alrededor de 1 minuto" />
          <button onClick={() => desk.setDialog("write")}>Pegar la letra</button>
        </section>
      </div>
      <p className="note">Las dos usan un modelo que marca cada palabra ({sizeOf(placer.size)}). Escribirla necesita además otro que entiende la voz ({sizeOf(writer.size)}).
        Se guardan en la computadora donde está Harmoscope y después funcionan sin internet. La memoria solo se usa mientras trabaja.</p>
    </Dialog>
  );
}

const Takes = ({ disk, memory, time }: { disk: string; memory: string; time: string }) => (
  <dl>
    <div><dt>Espacio en disco</dt><dd>{disk}</dd></div>
    <div><dt>Memoria (RAM)</dt><dd>{memory}, mientras trabaja</dd></div>
    <div><dt>Tiempo</dt><dd>{time} por canción</dd></div>
  </dl>
);

function WriteLyrics({ lyrics, desk }: DialogProps) {
  const { placer, writer } = lyrics.models;
  const text = textOf(lyrics.lines);
  const [draft, setDraft] = useState(text);
  const [chosen, setChosen] = useState(lyrics.language ?? "");
  const left = placer.missing + writer.missing;
  return (
    <Dialog title={text ? "Corregir la letra" : "Pegar la letra"} close={() => desk.setDialog(null)}>
      <p>Escribe un verso por línea, en el orden en que se cantan y con los estribillos cada vez que suenan. Al guardar, la app busca cuándo se canta cada palabra.
        {placer.missing > 0 && ` La primera vez descarga ${sizeOf(placer.missing)}.`}</p>
      {/* The keys of the player must not work while someone writes. */}
      <div className="fields words" onKeyDown={(e) => { if (e.key !== "Escape") e.stopPropagation(); }}>
        <textarea aria-label="Letra" rows={12} maxLength={20_000} value={draft} onChange={(e) => setDraft(e.target.value)} spellCheck={false} />
        <div className="confirm">
          <button className="primary" disabled={draft.trim() === text.trim()} onClick={() => desk.give(draft)}>Guardar</button>
          <button onClick={() => desk.setDialog(null)}>Cancelar</button>
        </div>
        {text && (
          <div className="again">
            <p>{lyrics.source === "heard" ? "Si salió en otro idioma, elígelo y la app la escribe otra vez." : "La app también puede escribirla al escuchar la voz."} Reemplaza la letra de arriba y usa unos 3 GB de memoria mientras trabaja.
              {left > 0 && ` Antes descarga ${sizeOf(left)}, una sola vez.`}</p>
            <Language chosen={chosen} choose={setChosen} />
            <button onClick={() => desk.hear(chosen || null)}>{lyrics.source === "heard" ? "Escribirla otra vez" : "Que la app la escriba"}</button>
          </div>
        )}
      </div>
    </Dialog>
  );
}
