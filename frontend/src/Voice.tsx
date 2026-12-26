import { memo, useMemo, useRef, type KeyboardEvent, type PointerEvent } from "react";
import { clock } from "./Home";
import { keyAt, lastAtOrBefore, noteNear, rulerOf, sungName, viewFloors, type Chord, type KeyChange, type SungNote } from "./music";

const SECOND = 6; // rem that one second takes
const SHORT = 0.22; // seconds; the name does not fit in a shorter note
const REST = 1.5; // seconds a note stays in view after the voice stops
const SPAN = 14; // semitones that fit in view
const AHEAD = 3; // seconds of what comes that are kept in view
const LINE = 0.25, MARGIN = 2.9; // where the fixed line is, as a share of the width and at least these rem; style.css repeats them
const REACH = 0.12; // seconds around a note that still count as touching it, because short ones are narrow

interface Props { notes: SungNote[] | null; failed: boolean; time: number; beats: number[]; chords: Chord[]; keys: KeyChange[]; onSeek: (time: number) => void }

/** The note the voice sings now, and the ones around it running past a fixed line. The view goes up and down with the voice. Touching one goes to where it starts. */
export function Voice({ notes, failed, time, beats, chords, keys, onSeek }: Props) {
  const touched = useRef(0);
  const named = useMemo(() => (notes ?? []).map((note) => {
    const beat = lastAtOrBefore(beats, (note.start + note.end) / 2, (t) => t);
    const chord = chords[lastAtOrBefore(chords, beat, (c) => c.beat)];
    return { ...note, name: sungName(note.note, chord, keyAt(keys, beat)) };
  }), [notes, beats, chords, keys]);

  const floors = useMemo(() => viewFloors(named, SPAN, AHEAD), [named]);

  if (!named.length) {
    return (
      <p className="voice empty" role="status">
        {failed ? "No se pudo escuchar la voz de esta canción." : notes ? "No se oye a nadie cantar en esta canción."
          : "Escuchando la voz para escribir sus notas. Solo pasa la primera vez."}
      </p>
    );
  }
  const at = lastAtOrBefore(named, time, (n) => n.start);
  const last = named[at];
  const key = keyAt(keys, lastAtOrBefore(beats, time, (t) => t));
  const started = last.start <= time;
  const sings = started && time < last.end;

  // The notes move under the finger, so what counts is where it went down.
  const touch = (event: PointerEvent<HTMLElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
    const at = time + (event.clientX - box.left - Math.max(box.width * LINE, MARGIN * rem)) / (SECOND * rem);
    touched.current = noteNear(named, at, REACH)?.start ?? at;
  };
  const press = (event: KeyboardEvent) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    event.stopPropagation(); // on the rest of the page the arrows go from beat to beat
    const to = event.key === "ArrowLeft" ? named.filter((n) => n.start < time - 0.01).pop() : named.find((n) => n.start > time + 0.01);
    if (to) onSeek(to.start);
  };
  return (
    <div className="voice">
      <p className={`sung${sings ? "" : " resting"}`}>
        <span>Voz</span>
        <strong aria-label="Nota de la voz">{started && time < last.end + REST ? last.name : "–"}</strong>
      </p>
      <div className="lane" role="slider" tabIndex={0} aria-label="Notas de la voz" title="Toca una nota para ir a ella"
        aria-valuemin={0} aria-valuemax={named.length} aria-valuenow={started ? named.indexOf(last) + 1 : 0} aria-valuetext={`${last.name} en ${clock(last.start)}`}
        onPointerDown={touch} onClick={() => onSeek(touched.current)} onKeyDown={press}>
        <div className="climb" style={{ "--floor": floors[at] / SPAN } as React.CSSProperties}>
          <Ruler tonic={key.tonic} mode={key.mode} floor={floors[at]} />
          <div className="run" style={{ transform: `translateX(${-time * SECOND}rem)` }}>
            <Notes notes={named} now={sings ? last.start : null} />
          </div>
        </div>
      </div>
    </div>
  );
}

/** Two lines in each octave with their names in a margin: the first note of the key and the fifth. */
const Ruler = memo(function Ruler({ tonic, mode, floor }: Pick<KeyChange, "tonic" | "mode"> & { floor: number }) {
  return rulerOf({ tonic, mode }).map(({ note, name }) => (
    <i key={note} className={note < floor || note > floor + SPAN ? "out" : ""} aria-hidden="true" style={{ "--height": note / SPAN } as React.CSSProperties}><b>{name}</b></i>
  ));
});

const Notes = memo(function Notes({ notes, now }: { notes: (SungNote & { name: string })[]; now: number | null }) {
  return notes.map(({ start, end, note, name }, i) => (
    <span key={start} className={start === now ? "singing" : ""}
      style={{ left: `${start * SECOND}rem`, width: `${(end - start) * SECOND}rem`, "--height": note / SPAN } as React.CSSProperties}>
      <b>{end - start >= SHORT && (name !== notes[i - 1]?.name || start - notes[i - 1].end > REST) && name}</b>
    </span>
  ));
});
