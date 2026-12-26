import { memo, useMemo } from "react";
import { keyAt, lastAtOrBefore, sungName, type Chord, type KeyChange, type SungNote } from "./music";

const SECOND = 6; // rem that one second takes
const SHORT = 0.22; // seconds; the name does not fit in a shorter note
const REST = 1.5; // seconds a note stays in view after the voice stops

interface Props { notes: SungNote[] | null; failed: boolean; time: number; beats: number[]; chords: Chord[]; keys: KeyChange[] }

/** The note the voice sings now, and the ones around it running past a fixed line. */
export function Voice({ notes, failed, time, beats, chords, keys }: Props) {
  const named = useMemo(() => (notes ?? []).map((note) => {
    const beat = lastAtOrBefore(beats, (note.start + note.end) / 2, (t) => t);
    const chord = chords[lastAtOrBefore(chords, beat, (c) => c.beat)];
    return { ...note, name: sungName(note.note, chord, keyAt(keys, beat)) };
  }), [notes, beats, chords, keys]);

  if (!named.length) {
    return (
      <p className="voice empty" role="status">
        {failed ? "No se pudo escuchar la voz de esta canción." : notes ? "No se oye a nadie cantar en esta canción."
          : "Escuchando la voz para escribir sus notas. Solo pasa la primera vez."}
      </p>
    );
  }
  const last = named[lastAtOrBefore(named, time, (n) => n.start)];
  const started = last.start <= time;
  const sings = started && time < last.end;
  return (
    <div className="voice">
      <p className={`sung${sings ? "" : " resting"}`}>
        <span>Voz</span>
        <strong aria-label="Nota de la voz">{started && time < last.end + REST ? last.name : "–"}</strong>
      </p>
      <div className="lane" aria-hidden="true">
        <div className="run" style={{ transform: `translateX(${-time * SECOND}rem)` }}>
          <Notes notes={named} now={sings ? last.start : null} />
        </div>
      </div>
    </div>
  );
}

const Notes = memo(function Notes({ notes, now }: { notes: (SungNote & { name: string })[]; now: number | null }) {
  // A few stray notes would squash the rest, so they stay at the edges.
  const pitches = notes.map((n) => n.note).sort((a, b) => a - b);
  const low = pitches[Math.floor(pitches.length * 0.02)];
  const range = Math.max(12, pitches[Math.floor(pitches.length * 0.98)] - low);
  return notes.map(({ start, end, note, name }) => (
    <span key={start} className={start === now ? "singing" : ""}
      style={{ left: `${start * SECOND}rem`, width: `${(end - start) * SECOND}rem`, "--height": Math.min(1, Math.max(0, (note - low) / range)) } as React.CSSProperties}>
      {end - start >= SHORT && name}
    </span>
  ));
});
