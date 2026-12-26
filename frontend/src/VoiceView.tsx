import { memo, useMemo } from "react";
import { Diagram, type Instrument } from "./Diagrams";
import { Missing } from "./Looks";
import { apart, type Change, type Line } from "./lyrics";
import { chordName, keyAt, type Chord, type KeyChange } from "./music";
import { HEARING, Lane, Sung, type Hearing, type NamedNote } from "./Voice";

const PACE = 9; // rem that one second takes
const LETTER = 0.74; // rem that a letter of the words takes, and of the chords
const CHORD = 0.85;

interface Props {
  notes: NamedNote[]; hearing: Hearing; hear: () => void; time: number; beats: number[]; keys: KeyChange[]; lines: Line[]; now: number | null; changes: Change[];
  current: Chord | undefined; instrument: Instrument; onSeek: (time: number) => void;
}

/** The voice in large, with its words and the chords under it and the chord of now in the corner. */
export function VoiceView({ notes, hearing, hear, time, beats, keys, lines, now, changes, current, instrument, onSeek }: Props) {
  if (hearing !== "ready") return <NoVoice hearing={hearing} hear={hear} />;
  const key = keyAt(keys, current?.beat ?? 0);
  return (
    <section className="view voice-view" aria-label="Voz">
      <div className="side">
        <Sung notes={notes} time={time} />
        <div className={`held ${instrument}`}>
          <strong aria-label="Acorde actual">{current ? chordName(current, key) : " "}</strong>
          {instrument !== "none" && <Diagram instrument={instrument} chord={current} musicalKey={key} tight />}
        </div>
      </div>
      <Lane notes={notes} time={time} beats={beats} keys={keys} onSeek={onSeek} pace={PACE} span={16}
        foot={<Words lines={lines} changes={changes} now={now} sounding={changes.findLast((c) => c.start <= time + 0.02)?.start} />} />
    </section>
  );
}

export const NoVoice = ({ hearing, hear }: { hearing: Exclude<Hearing, "ready">; hear: () => void }) => (
  <Missing title={hearing === "listening" ? "Escuchando la voz" : hearing === "later" ? "Faltan las notas de la voz" : "Sin notas de la voz"}>
    <p role="status">{HEARING[hearing]}{hearing === "later" && " Tarda unos segundos."}</p>
    {(hearing === "later" || hearing === "failed") && <button className="primary" onClick={hear}>{hearing === "later" ? "Sacar las notas" : "Volver a intentarlo"}</button>}
  </Missing>
);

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
