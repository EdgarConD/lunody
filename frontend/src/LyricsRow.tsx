import { memo, useMemo, useState } from "react";
import { Dialog } from "./Dialog";
import { chordsOver, counted, LANGUAGES, lineAt, progress, room, sizeOf, textOf, voiceAfter, wave, widthOf, wordAt, type Change, type Line, type Lyrics } from "./lyrics";
import type { LyricsDesk } from "./useLyrics";

interface Props { desk: LyricsDesk; time: number; duration: number; beats: number[]; changes: Change[]; onSeek: (time: number) => void }

/** The line that is sung, with its chords over the words where they change, and the one that follows. A song without lyrics has no such row. */
export function LyricsRow({ desk, time, duration, beats, changes, onSeek }: Props) {
  const { lyrics, error, stop, retry, setDialog } = desk;
  const status = lyrics?.status;
  const lines = lyrics?.lines ?? [];
  const problem = error || (status === "failed" ? lyrics?.error : "");
  const empty = status === "ready" && !lines.length && lyrics?.source === "heard";
  return (
    <>
      {desk.shown && (problem || status === "working" || lines.length > 0 || empty) && (
        <div className="lyrics">
          {problem ? <><p role="alert">{problem}</p><button onClick={retry}>Reintentar</button>{lyrics && <button onClick={stop}>Cerrar</button>}</>
            : lyrics && status === "working" ? (
              <>
                <p role="status">{progress(lyrics)}{Boolean(lyrics.part) && <progress value={lyrics.part} aria-hidden="true" />}</p>
                <button disabled={lyrics.step === "stopping"} onClick={stop}>Detener</button>
              </>
            )
            : empty ? <><p>No se oye letra en esta canción.</p><button onClick={() => setDialog("write")}>Pegar la letra</button></>
            : (
              <>
                <Now lines={lines} time={time} duration={duration} beats={beats} changes={changes} onSeek={onSeek} />
                <button className="correct" onClick={() => setDialog("write")} aria-label="Corregir la letra" title="Corregir la letra">
                  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20l1-4.5L16.5 4 20 7.5 8.5 19zM14 6.5l3.5 3.5" /></svg>
                </button>
              </>
            )}
        </div>
      )}
      {lyrics && desk.dialog === "choose" && <ChooseLyrics lyrics={lyrics} desk={desk} />}
      {lyrics && desk.dialog === "write" && <WriteLyrics lyrics={lyrics} desk={desk} />}
    </>
  );
}

function Now({ lines, time, duration, beats, changes, onSeek }: { lines: Line[] } & Omit<Props, "desk">) {
  const voice = voiceAfter(lines, time, duration);
  const at = lineAt(lines, time);
  const count = voice === null ? -1 : counted(beats, voice, time);
  const waits = voice !== null && count < 0;
  return (
    <>
      {voice !== Infinity && (
        <Sung line={lines[at]} until={lines[at + 1]?.[0][0] ?? duration} changes={changes} now={wordAt(lines[at], time)} waits={waits} onSeek={onSeek} />
      )}
      {voice === null ? <p className="coming" aria-hidden="true">{lines[at + 1] && textOf([lines[at + 1]])}</p> : (
        <span className="wave" role="img" aria-label="Parte instrumental">
          {wave(beats, time).map((height, i) => <i key={i} className={i < count ? "on" : ""} style={{ "--height": count < 0 ? height : i < count ? 1 : 0 } as React.CSSProperties} />)}
        </span>
      )}
    </>
  );
}

interface SungProps { line: Line; until: number; changes: Change[]; now: number; waits: boolean; onSeek: (time: number) => void }

const Sung = memo(function Sung({ line, until, changes, now, waits, onSeek }: SungProps) {
  const { over, after } = useMemo(() => chordsOver(line, until, changes), [line, until, changes]);
  return (
    <div className={`line${waits ? " waits" : ""}`} aria-label="Letra" style={{ "--letters": widthOf(line) } as React.CSSProperties}>
      {line.map(([start, , text], i) => (
        <button key={i} tabIndex={-1} className={i === now ? "now" : ""} title="Toca una palabra para ir a ella" onClick={() => onSeek(start)}>
          <b>{over[i].join(" ")}</b>{text}
        </button>
      ))}
      {after.length > 0 && <span><b>{after.join(" ")}</b>{"\u00a0"}</span>}
    </div>
  );
});

/** The part of the menu of the song about its lyrics. */
export function LyricsOptions({ desk, close }: { desk: LyricsDesk; close: () => void }) {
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
        Se guardan en la computadora donde está Chord Maker y después funcionan sin internet. La memoria solo se usa mientras trabaja.</p>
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
