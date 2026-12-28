import { memo, useLayoutEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import { Bunny } from "./Bunny";
import { clock } from "./Home";
import { keyAt, lastAtOrBefore, noteNear, rulerOf, shotsOf, sungName, type Chord, type KeyChange, type SungNote } from "./music";
import { strokes, type Point } from "./singer";
import { tr, type Text } from "./translate";

const SHORT = 0.22; // seconds; the name does not fit in a shorter note
const REST = 1.5; // seconds a note stays in view after the voice stops
const AHEAD = 3; // seconds of what comes that are kept in view
const READY = 1.2; // seconds before a note shows up when the view starts to make room for it
const PAGE = 10; // seconds; only the pages of notes around the moment are drawn
const LINE = 0.25, MARGIN = 2.9; // where the fixed line is, as a share of the width and at least these rem; style.css repeats them
const REACH = 0.12; // seconds around a note that still count as touching it, because short ones are narrow
const ROOM = 6; // semitones above and below the view where the line of the person can go

export type NamedNote = SungNote & { name: string };

export function useNamed(notes: SungNote[] | null, beats: number[], chords: Chord[], keys: KeyChange[]): NamedNote[] {
  return useMemo(() => (notes ?? []).map((note) => {
    const beat = lastAtOrBefore(beats, (note.start + note.end) / 2, (t) => t);
    const chord = chords[lastAtOrBefore(chords, beat, (c) => c.beat)];
    return { ...note, name: sungName(note.note, chord, keyAt(keys, beat)) };
  }), [notes, beats, chords, keys]);
}

/** What there is of the notes of the voice when there are none to show. */
export type Hearing = "listening" | "failed" | "silent" | "later" | "ready";
export const HEARING: Record<Exclude<Hearing, "ready">, Text> = {
  listening: "Escuchando la voz para escribir sus notas. Solo pasa la primera vez.",
  failed: "No se pudo escuchar la voz de esta canción.",
  silent: "No se oye a nadie cantar en esta canción.",
  later: "Las notas de la voz de esta canción no se han sacado.",
};

/** The rabbit listens too, and lets its ears fall if nobody sings. What went wrong is told without it. */
export const Listener = ({ hearing }: { hearing: Hearing }) =>
  hearing === "listening" ? <Bunny mood="listens" /> : hearing === "silent" ? <Bunny mood="droops" /> : null;

/** The note the voice sings now. In the rests it stays a moment, softer. */
export function Sung({ notes, time }: { notes: NamedNote[]; time: number }) {
  const last = notes[lastAtOrBefore(notes, time, (n) => n.start)];
  const started = last.start <= time;
  return (
    <p className={`sung${started && time < last.end ? "" : " resting"}`}>
      <span>{tr("Voz")}</span>
      <strong aria-label={tr("Nota de la voz")}>{started && time < last.end + REST ? last.name : "–"}</strong>
    </p>
  );
}

interface LaneProps {
  notes: NamedNote[]; time: number; beats: number[]; keys: KeyChange[]; onSeek: (time: number) => void;
  /** Rem that one second takes, and semitones that fit in view. With `widest`, the view goes back up to that many to fit all that is on screen. */
  pace?: number; span?: number; widest?: number;
  /** What the person sings, over the notes. */
  line?: Point[];
  /** What goes under the notes and moves with them. */
  foot?: ReactNode;
}

/** The notes of the voice running past a fixed line. The view goes up and down with the voice, and back before a big leap. Touching a note goes to where it starts. */
export function Lane({ notes, time, beats, keys, onSeek, pace = 6, span: closest = 14, widest = closest, line, foot }: LaneProps) {
  const touched = useRef(0);
  const [box, sides] = useSides(pace);
  const zooms = widest > closest;
  const [behind, ahead] = zooms ? [sides.behind, sides.ahead + READY] : [0, AHEAD];
  const shots = useMemo(() => shotsOf(notes, { span: closest, widest, behind, ahead }), [notes, closest, widest, behind, ahead]);
  const { floor, span } = shots[lastAtOrBefore(shots, time, (s) => s.time)];
  // After a jump the view is already where it has to be.
  const drawn = useRef(time);
  const jumped = Math.abs(time - drawn.current) > 1;
  useLayoutEffect(() => { drawn.current = time; });
  const page = Math.floor(time / PAGE) * PAGE;
  const near = useMemo(() => notes.filter((n) => n.end > page - behind - PAGE && n.start < page + 2 * PAGE + Math.max(ahead, sides.ahead)), [notes, page, behind, ahead, sides.ahead]);
  const at = lastAtOrBefore(notes, time, (n) => n.start);
  const last = notes[at];
  const key = keyAt(keys, lastAtOrBefore(beats, time, (t) => t));
  const started = last.start <= time;
  const sings = started && time < last.end;
  const moved = { transform: `translateX(${-time * pace}rem)` };

  // The notes move under the finger, so what counts is where it went down.
  const touch = (event: PointerEvent<HTMLElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
    const at = time + (event.clientX - box.left - Math.max(box.width * LINE, MARGIN * rem)) / (pace * rem);
    touched.current = noteNear(notes, at, REACH)?.start ?? at;
  };
  const press = (event: KeyboardEvent) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    event.stopPropagation(); // on the rest of the page the arrows go from beat to beat
    const to = event.key === "ArrowLeft" ? notes.filter((n) => n.start < time - 0.01).pop() : notes.find((n) => n.start > time + 0.01);
    if (to) onSeek(to.start);
  };
  return (
    <div ref={box} className={`lane${foot ? " footed" : ""}`} role="slider" tabIndex={0} aria-label={tr("Notas de la voz")} title={tr("Toca una nota para ir a ella")}
      aria-valuemin={0} aria-valuemax={notes.length} aria-valuenow={started ? at + 1 : 0} aria-valuetext={tr("{note} en {moment}", { note: last.name, moment: clock(last.start) })}
      onPointerDown={touch} onClick={() => onSeek(touched.current)} onKeyDown={press}>
      <div className={`climb${jumped ? " jumped" : ""}`} style={{ "--floor": floor, "--span": span } as React.CSSProperties}>
        <Ruler tonic={key.tonic} mode={key.mode} floor={floor} span={span} />
        <div className="run" style={moved}>
          <Notes notes={near} now={sings ? last.start : null} pace={pace} />
          {line && line.length > 1 && <Trace line={line} floor={floor} pace={pace} span={span} />}
        </div>
      </div>
      {foot && <div className="foot"><div className="run" style={moved}>{foot}</div></div>}
    </div>
  );
}

/** The seconds that fit at each side of the fixed line. */
function useSides(pace: number) {
  const box = useRef<HTMLDivElement>(null);
  const [sides, setSides] = useState({ behind: 2, ahead: 6 });
  useLayoutEffect(() => {
    const measure = () => {
      const second = pace * parseFloat(getComputedStyle(document.documentElement).fontSize);
      const width = box.current!.clientWidth;
      const line = Math.max(width * LINE, (MARGIN * second) / pace);
      const [behind, ahead] = [line, width - line].map((side) => Math.round((side / second) * 2) / 2);
      setSides((was) => (was.behind === behind && was.ahead === ahead ? was : { behind, ahead }));
    };
    const watch = new ResizeObserver(measure);
    watch.observe(box.current!);
    measure();
    return () => watch.disconnect();
  }, [pace]);
  return [box, sides] as const;
}

/** Two lines in each octave with their names in a margin: the first note of the key and the fifth. */
const Ruler = memo(function Ruler({ tonic, mode, floor, span }: Pick<KeyChange, "tonic" | "mode"> & { floor: number; span: number }) {
  return rulerOf({ tonic, mode }).map(({ note, name }) => (
    <i key={note} className={note < floor || note > floor + span ? "out" : ""} aria-hidden="true" style={{ "--height": note } as React.CSSProperties}><b>{name}</b></i>
  ));
});

const Notes = memo(function Notes({ notes, now, pace }: { notes: NamedNote[]; now: number | null; pace: number }) {
  return notes.map(({ start, end, note, name }, i) => (
    <span key={start} className={start === now ? "singing" : ""}
      style={{ left: `${start * pace}rem`, width: `${(end - start) * pace}rem`, "--height": note } as React.CSSProperties}>
      <b>{end - start >= SHORT && (name !== notes[i - 1]?.name || start - notes[i - 1].end > REST) && name}</b>
    </span>
  ));
});

/** The line of the person: one color where it is in tune and another where it is not. */
function Trace({ line, floor, pace, span }: { line: Point[]; floor: number; pace: number; span: number }) {
  const [from, to] = [line[0].time, line[line.length - 1].time];
  const [low, tall] = [floor - ROOM, span + 2 * ROOM];
  return (
    <svg className="trace" aria-hidden="true" viewBox={`0 0 ${Math.max(0.01, to - from)} ${tall}`} preserveAspectRatio="none"
      style={{ left: `${from * pace}rem`, width: `${(to - from) * pace}rem`, "--height": low, "--tall": tall } as React.CSSProperties}>
      {strokes(line).map(({ good, points }) => (
        <polyline key={points[0].time} className={good ? "good" : ""} points={points.map((p) => `${(p.time - from).toFixed(3)},${(low + tall - p.note).toFixed(2)}`).join(" ")} />
      ))}
    </svg>
  );
}

interface Props { notes: NamedNote[]; hearing: Hearing; hear: () => void; time: number; beats: number[]; keys: KeyChange[]; onSeek: (time: number) => void }

/** The strip of the voice in the header of the sheet. */
export function Voice({ notes, hearing, hear, time, beats, keys, onSeek }: Props) {
  if (hearing !== "ready") return <p className="voice empty" role="status"><Listener hearing={hearing} />{tr(HEARING[hearing])}{(hearing === "later" || hearing === "failed") && <button onClick={hear}>{tr(hearing === "later" ? "Sacarlas" : "Reintentar")}</button>}</p>;
  return (
    <div className="voice">
      <Sung notes={notes} time={time} />
      <Lane notes={notes} time={time} beats={beats} keys={keys} onSeek={onSeek} />
    </div>
  );
}
