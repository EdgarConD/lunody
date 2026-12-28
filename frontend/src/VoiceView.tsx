import { memo, useEffect, useMemo, useState } from "react";
import { getSecurePage } from "./api";
import { Bunny } from "./Bunny";
import { Diagram, type Instrument } from "./Diagrams";
import { Missing, type LyricSize } from "./Looks";
import { LyricsState } from "./LyricsRow";
import { apart, type Change, type Line } from "./lyrics";
import { chordName, keyAt, sungName, type Chord, type KeyChange } from "./music";
import type { Player } from "./player";
import { Singer } from "./singer";
import { joined, tr } from "./translate";
import type { LyricsDesk } from "./useLyrics";
import { Verses } from "./Verses";
import { HEARING, Lane, Listener, Sung, type Hearing, type NamedNote } from "./Voice";

const PACE = 9; // rem that one second takes
const LETTER = 0.74; // rem that a letter of the words takes, and of the chords
const CHORD = 0.85;
const ENOUGH = 60; // looks before saying how much was in tune

interface Props {
  player: Player | null; notes: NamedNote[]; hearing: Hearing; hear: () => void; time: number; duration: number; speed: number; beats: number[]; keys: KeyChange[];
  desk: LyricsDesk; lines: Line[]; now: number | null; size: LyricSize; changes: Change[]; current: Chord | undefined; instrument: Instrument; onSeek: (time: number) => void;
}

/** The notes of the voice in large, with the line of whoever sings along, the lyrics and the chord of now in the corner. Small lyrics run with the notes; large ones are read a line at a time. */
export function VoiceView({ player, notes, hearing, hear, time, duration, speed, beats, keys, desk, lines, now, size, changes, current, instrument, onSeek }: Props) {
  const singer = useSinger(player, notes);
  const large = size !== "small" && desk.shown;
  const ready = hearing === "ready";
  if (!ready && !(large && lines.length)) return <NoVoice hearing={hearing} hear={hear} />;
  const key = keyAt(keys, current?.beat ?? 0);
  const on = singer.state === "on";
  return (
    <section className={`view voice-view${large ? ` ${size}` : ""}${on ? " singing-along" : ""}`} aria-label={tr("Voz")}>
      <div className="side">
        {ready && <Sung notes={notes} time={time} />}
        {ready && <Microphone singer={singer} name={singer.note === null ? "–" : sungName(singer.note, undefined, key)} />}
        <div className={`held ${instrument}`}>
          <strong key={current && chordName(current, key)} aria-label={tr("Acorde actual")}>{current ? chordName(current, key) : "\u00a0"}</strong>
          {instrument !== "none" && <Diagram instrument={instrument} chord={current} musicalKey={key} tight />}
        </div>
      </div>
      {ready ? (
        <Lane notes={notes} time={time} beats={beats} keys={keys} onSeek={onSeek} pace={PACE} span={16} widest={32} line={singer.line}
          foot={!large && <Words lines={lines} changes={changes} now={now} sounding={changes.findLast((c) => c.start <= time + 0.02)?.start} />} />
      ) : <p className="unheard" role="status"><Listener hearing={hearing} />{tr(HEARING[hearing])}{hearing !== "listening" && hearing !== "silent" && <button onClick={hear}>{tr(hearing === "later" ? "Sacarlas" : "Reintentar")}</button>}</p>}
      {large && (lines.length && desk.lyrics?.status !== "working"
        ? <Verses lines={lines} time={time} duration={duration} speed={speed} beats={beats} changes={changes} onSeek={onSeek} /> : <NoLyrics desk={desk} />)}
      {singer.problem && <Problem singer={singer} />}
    </section>
  );
}

/** The microphone, closed when the person leaves. */
function useSinger(player: Player | null, notes: NamedNote[]) {
  const [, draw] = useState(0);
  const [singer] = useState(() => new Singer(() => draw((n) => n + 1)));
  useEffect(() => { Object.assign(singer, { player, notes }); }, [singer, player, notes]);
  useEffect(() => () => singer.stop(), [singer]);
  return singer;
}

/** Turns the microphone on and off. Its lamp is lit while it listens. `name` is the note the person sings. */
function Microphone({ singer, name }: { singer: Singer; name: string }) {
  const { state, total, hits, echo } = singer;
  const label = tr(({ off: "Cantar con el micrófono", asking: "Esperando el permiso del micrófono", on: "Apagar el micrófono" } as const)[state]);
  return (
    <div className="sing">
      <button className="mic" aria-pressed={state === "on"} disabled={state === "asking"} aria-label={label} title={label} onClick={() => (state === "on" ? singer.stop() : void singer.start())}>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7" /></svg>
        <i />
      </button>
      {state === "on" && (
        <p className="you">
          <strong aria-label={tr("Tu nota")}>{name}</strong>
          <span>{total > ENOUGH ? tr("a tono {n} %", { n: Math.round((hits / total) * 100) }) : tr("tu nota")}</span>
          {echo && <span className="leak">{tr("Oye la canción. Con audífonos te sigue mejor.")}</span>}
        </p>
      )}
    </div>
  );
}

/** Why the microphone does not work. On another device it needs the https address, so there is a way to it. */
function Problem({ singer: { problem, insecure } }: { singer: Singer }) {
  const [page, setPage] = useState<string | null>(null);
  useEffect(() => { if (insecure) getSecurePage().then(setPage, () => undefined); }, [insecure]);
  return (
    <div className="notice" role="alert">
      <p>{joined(problem, page ? tr("La primera vez avisa que no conoce la página, porque la hace tu propia computadora: toca \"Mostrar detalles\" y luego \"visitar este sitio web\". Un teléfono de tu empresa puede no permitirlo; lo demás funciona igual.") : insecure && tr("Cierra Lunody en la computadora y ábrelo otra vez."))}</p>
      {page && <button className="primary" onClick={() => location.assign(page)}>{tr("Abrir la conexión segura")}</button>}
    </div>
  );
}

const NoVoice = ({ hearing, hear }: { hearing: Exclude<Hearing, "ready">; hear: () => void }) => (
  <Missing title={tr(hearing === "listening" ? "Escuchando la voz" : hearing === "later" ? "Faltan las notas de la voz" : "Sin notas de la voz")} drawing={<Listener hearing={hearing} />}>
    <p role="status">{joined(tr(HEARING[hearing]), hearing === "later" && tr("Tarda unos segundos."))}</p>
    {(hearing === "later" || hearing === "failed") && <button className="primary" onClick={hear}>{tr(hearing === "later" ? "Sacar las notas" : "Volver a intentarlo")}</button>}
  </Missing>
);

/** In the place of the large lyrics, how they are coming or the way to have them. */
function NoLyrics({ desk }: { desk: LyricsDesk }) {
  const { lyrics, error, setDialog } = desk;
  if (error || !lyrics || lyrics.status === "working" || lyrics.status === "failed") return (
    <div className="missing">
      {!error && lyrics?.status === "working" && <Bunny mood={lyrics.step === "download" ? "fills" : "listens"} part={lyrics.step === "download" ? lyrics.part ?? 0 : 1} />}
      <LyricsState desk={desk} />
    </div>
  );
  const heard = lyrics.source === "heard";
  return (
    <Missing title={tr(heard ? "No se oye letra en esta canción" : "Esta canción todavía no tiene letra")} drawing={heard && <Bunny mood="droops" />}>
      <p>{tr(heard ? "Si la tiene, puedes pegarla tú." : "La app puede escribirla al escuchar la voz, o puedes pegar la tuya.")}</p>
      <button className="primary" onClick={() => setDialog(heard ? "write" : "choose")}>{tr(heard ? "Pegar la letra" : "Obtener la letra")}</button>
    </Missing>
  );
}

/** `now` is the start of the word that is sung, and `sounding` that of the chord. */
const Words = memo(function Words({ lines, changes, now, sounding }: { lines: Line[]; changes: Change[]; now: number | null; sounding: number | undefined }) {
  const words = useMemo(() => apart(lines.flat().map(([start, , text]) => ({ start, text: text.trim() })), PACE, LETTER), [lines]);
  const chords = useMemo(() => apart(changes.map(({ start, name }) => ({ start, text: name })), PACE, CHORD), [changes]);
  return (
    <>
      {words.map(({ start, text, left }, i) => <span key={i} className={`word${start === now ? " on" : ""}`} style={{ left: `${left}rem` }}>{text}</span>)}
      {chords.map(({ start, text, left }) => <span key={start} className={`name${start === sounding ? " on" : ""}`} style={{ left: `${left}rem` }}>{text}</span>)}
    </>
  );
});
