import { memo, useMemo, useState, type ReactNode } from "react";
import { Dialog } from "./Dialog";
import { Icon, Option } from "./Looks";
import { chordsOver, counted, LANGUAGES, TRIED, lineAt, progress, room, sizeOf, textOf, voiceAfter, wave, widthOf, wordAt, type Change, type Line, type Lyrics } from "./lyrics";
import { joined, tongue, tr, useTongue, type Text } from "./translate";
import { forgetWords, keepWords, keptWords } from "./unsaved";
import type { LyricsDesk } from "./useLyrics";

/** How the lyrics are coming, while there is something to tell. Once they are there, each view writes them in its own way. */
export function LyricsState({ desk }: { desk: LyricsDesk }) {
  const { lyrics, error, stop, retry } = desk;
  const status = lyrics?.status;
  const problem = error || (status === "failed" ? lyrics?.error : "");
  if (problem) return <><p role="alert">{problem}</p><button onClick={retry}>{tr("Reintentar")}</button>{lyrics && <button onClick={stop}>{tr("Cerrar")}</button>}</>;
  if (!lyrics || status !== "working") return null;
  return (
    <>
      <p role="status">{progress(lyrics)}{Boolean(lyrics.part) && <progress value={lyrics.part} aria-hidden="true" />}</p>
      <button disabled={lyrics.step === "stopping"} onClick={stop}>{tr("Detener")}</button>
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
      {empty && !error ? <><p>{tr("No se oye letra en esta canción.")}</p><button onClick={() => setDialog("write")}>{tr("Pegar la letra")}</button></> : <LyricsState desk={desk} />}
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
  useTongue();
  const { over, after } = useMemo(() => chordsOver(line, until, changes), [line, until, changes]);
  return (
    <div className={`line${waits ? " waits" : ""}`} aria-label={tr("Letra")} style={{ "--letters": widthOf(line) } as React.CSSProperties}>
      {line.map(([start, , text], i) => (
        <button key={i} tabIndex={-1} className={i === now ? "now" : ""} title={tr("Toca una palabra para ir a ella")} onClick={() => onSeek(start)}>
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
  <span className="wave" role="img" aria-label={tr("Parte instrumental")}>
    {wave(beats, time).map((height, i) => <i key={i} className={i < count ? "on" : ""} style={{ "--height": count < 0 ? height : i < count ? 1 : 0 } as React.CSSProperties} />)}
  </span>
);

/** The line of the options about the lyrics: `children` is how they are seen, once there are some. */
export function LyricsOption({ desk, close, now, children }: { desk: LyricsDesk; close: () => void; now: Text; children: ReactNode }) {
  const { lyrics, setDialog } = desk;
  const some = Boolean(lyrics?.lines.length);
  const busy = !lyrics || lyrics.status === "working";
  const ask = (dialog: "write" | "choose") => { close(); setDialog(dialog); };
  if (!some) return <Option name="Letra"><button disabled={busy} onClick={() => ask("choose")}>{tr("Obtener la letra")}</button></Option>;
  return (
    <Option name="Letra" now={now}>
      {children}
      <button className="only" disabled={busy} aria-label={tr("Corregir la letra")} title={tr("Corregir la letra")} onClick={() => ask("write")}><Icon name="edit" /></button>
    </Option>
  );
}

export function LyricsAlways({ desk: { lyrics, always, setAlways } }: { desk: LyricsDesk }) {
  const able = lyrics && !lyrics.models.placer.missing && !lyrics.models.writer.missing;
  return (
    <Option name="Letra automática">
      <label className="check" title={able || always ? undefined : tr("Primero obtén la letra de una canción: ahí se descarga lo que necesita")}>
        <input type="checkbox" checked={always} disabled={!able && !always} onChange={(e) => setAlways(e.target.checked)} />
        {tr("Escribirla al abrir cada canción (usa unos 3 GB de memoria)")}
      </label>
    </Option>
  );
}

export function SongLanguage({ chosen, choose }: { chosen: string; choose: (code: string) => void }) {
  const { compare } = new Intl.Collator(tongue());
  const named = LANGUAGES.map(([code, name]) => [code, tr(name)]);
  const offered = [...named.slice(0, TRIED), ...named.slice(TRIED).sort((a, b) => compare(a[1], b[1]))];
  return (
    <select aria-label={tr("Idioma de la canción")} value={chosen} onChange={(e) => choose(e.target.value)}>
      <option value="">{tr("Que detecte el idioma")}</option>
      {offered.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
    </select>
  );
}

interface DialogProps { lyrics: Lyrics; desk: LyricsDesk }

/** The two ways to have lyrics, with what each one takes from the computer before anything is downloaded. */
function ChooseLyrics({ lyrics, desk }: DialogProps) {
  const { placer, writer } = lyrics.models;
  const [chosen, setChosen] = useState("");
  return (
    <Dialog title={tr("Obtener la letra")} close={() => desk.setDialog(null)}>
      <p>{tr("Es opcional. Los acordes y las notas de la voz funcionan igual sin ella.")}</p>
      <div className="ways">
        <section>
          <h3>{tr("Que la app la escriba")}</h3>
          <p>{tr("Escucha la voz y escribe lo que se canta. Puede fallar algunas palabras, que luego corriges.")}</p>
          <Takes disk={room(placer, writer)} memory={tr("unos 3 GB")} time={tr("de 1 a 3 minutos")} />
          <SongLanguage chosen={chosen} choose={setChosen} />
          <button className="primary" onClick={() => desk.hear(chosen || null)}>{tr("Escribir la letra")}</button>
        </section>
        <section>
          <h3>{tr("Pegar la tuya")}</h3>
          <p>{tr("Tú pones el texto y la app busca cuándo se canta cada palabra. Queda más exacta.")}</p>
          <Takes disk={room(placer)} memory={tr("unos 2 GB")} time={tr("alrededor de 1 minuto")} />
          <button onClick={() => desk.setDialog("write")}>{tr("Pegar la letra")}</button>
        </section>
      </div>
      <p className="note">{joined(
        tr("Las dos usan un modelo que marca cada palabra ({placer}). Escribirla necesita además otro que entiende la voz ({writer}).", { placer: sizeOf(placer.size), writer: sizeOf(writer.size) }),
        tr("Se guardan en la computadora donde está Lunody y después funcionan sin internet. La memoria solo se usa mientras trabaja."),
      )}</p>
    </Dialog>
  );
}

const Takes = ({ disk, memory, time }: { disk: string; memory: string; time: string }) => (
  <dl>
    <div><dt>{tr("Espacio en disco")}</dt><dd>{disk}</dd></div>
    <div><dt>{tr("Memoria (RAM)")}</dt><dd>{tr("{memory}, mientras trabaja", { memory })}</dd></div>
    <div><dt>{tr("Tiempo")}</dt><dd>{tr("{time} por canción", { time })}</dd></div>
  </dl>
);

function WriteLyrics({ lyrics, desk }: DialogProps) {
  const { placer, writer } = lyrics.models;
  const text = textOf(lyrics.lines);
  const [draft, setDraft] = useState(() => keptWords(desk.songId, text) ?? text);
  const write = (next: string) => { setDraft(next); keepWords(desk.songId, text, next); };
  const [chosen, setChosen] = useState(lyrics.language ?? "");
  const left = placer.missing + writer.missing;
  return (
    <Dialog title={tr(text ? "Corregir la letra" : "Pegar la letra")} close={() => desk.setDialog(null)}>
      <p>{joined(
        tr("Escribe un verso por línea, en el orden en que se cantan y con los estribillos cada vez que suenan. Al guardar, la app busca cuándo se canta cada palabra."),
        placer.missing > 0 && tr("La primera vez descarga {size}.", { size: sizeOf(placer.missing) }),
      )}</p>
      {/* The keys of the player must not work while someone writes. */}
      <div className="fields words" onKeyDown={(e) => { if (e.key !== "Escape") e.stopPropagation(); }}>
        <textarea aria-label={tr("Letra")} rows={12} maxLength={20_000} value={draft} onChange={(e) => write(e.target.value)} spellCheck={false} />
        <div className="confirm">
          <button className="primary" disabled={draft.trim() === text.trim()} onClick={() => desk.give(draft)}>{tr("Guardar")}</button>
          <button onClick={() => { forgetWords(desk.songId); desk.setDialog(null); }}>{tr("Cancelar")}</button>
        </div>
        {text && (
          <div className="again">
            <p>{joined(
              tr(lyrics.source === "heard" ? "Si salió en otro idioma, elígelo y la app la escribe otra vez." : "La app también puede escribirla al escuchar la voz."),
              tr("Reemplaza la letra de arriba y usa unos 3 GB de memoria mientras trabaja."),
              left > 0 && tr("Antes descarga {size}, una sola vez.", { size: sizeOf(left) }),
            )}</p>
            <SongLanguage chosen={chosen} choose={setChosen} />
            <button onClick={() => desk.hear(chosen || null)}>{tr(lyrics.source === "heard" ? "Escribirla otra vez" : "Que la app la escriba")}</button>
          </div>
        )}
      </div>
    </Dialog>
  );
}
