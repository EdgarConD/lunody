import { memo, useEffect, useMemo, useRef } from "react";
import { Diagram } from "./Diagrams";
import type { Bars } from "./Looks";
import { wordsUnder, type Line, type Word } from "./lyrics";
import { chordName, keyAt, keyName, lastAtOrBefore, placesIn, type Bar, type Chord, type KeyChange } from "./music";
import { Sign } from "./Sign";

interface Props {
  bars: Bar[]; chords: Chord[]; keys: KeyChange[]; beatsPerBar: number; beat: number; selected: number | null;
  loop: { from: number; to: number } | null; playing: boolean; doubts: boolean; changed: Set<number>; clashing: Set<number>; onSelect: (beat: number) => void;
  /** Only the names of the chords, or how to play them too. */
  show: Bars;
  /** The words to write under the bars, if any, and the start of the one that is sung. */
  lines: Line[]; beats: number[]; word: number | null; onSeek: (time: number) => void;
}

const NONE = { from: 0, words: [] };

export function Sheet({ bars, chords, keys, beatsPerBar, beat, selected, loop, playing, doubts, changed, clashing, onSelect, show, lines, beats, word, onSeek }: Props) {
  const list = useRef<HTMLOListElement>(null);
  const byBeat = useMemo(() => new Map(chords.map((c) => [c.beat, c])), [chords]);
  const under = useMemo(() => (lines.length ? wordsUnder(bars, beats, lines) : null), [bars, beats, lines]);
  const here = bars.findIndex((b) => beat >= b.first && beat < b.last);
  const target = selected === null ? here : bars.findIndex((b) => selected >= b.first && selected < b.last);

  const seen = useRef(target);
  useEffect(() => {
    // In pause the sheet only moves when the song was taken to another bar.
    if (!playing && selected === null && seen.current === target) return;
    seen.current = target;
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    list.current?.children[target]?.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
  }, [target, playing, selected]);

  return (
    <ol className={`sheet shows-${show}`} ref={list}>
      {bars.map((bar, i) => (
        <BarView key={bar.first} bar={bar} byBeat={byBeat} doubts={doubts} changed={changed} clashing={clashing} keys={keys} slots={Math.max(beatsPerBar, bar.last - bar.first)}
          beat={i === here ? beat : null}
          selected={selected !== null && selected >= bar.first && selected < bar.last ? selected : null}
          looped={loop !== null && i >= Math.min(loop.from, loop.to) && i <= Math.max(loop.from, loop.to)}
          onSelect={onSelect} show={show} held={show === "name" ? undefined : heldAt(chords, bar.first)}
          under={under ? under[i] ?? NONE : null} word={under?.[i].words.some((w) => w[0] === word) ? word : null} onSeek={onSeek} />
      ))}
    </ol>
  );
}

/** The chord that was already sounding when a beat comes. */
function heldAt(chords: Chord[], beat: number): Chord | undefined {
  const last = chords[lastAtOrBefore(chords, beat, (c) => c.beat)];
  return last?.beat <= beat ? last : undefined;
}

interface BarProps {
  bar: Bar; byBeat: Map<number, Chord>; keys: KeyChange[]; slots: number; beat: number | null; selected: number | null;
  looped: boolean; doubts: boolean; changed: Set<number>; clashing: Set<number>; onSelect: (beat: number) => void;
  show: Bars; held: Chord | undefined; under: { from: number; words: Word[] } | null; word: number | null; onSeek: (time: number) => void;
}

const sameBar = (a: BarProps, b: BarProps) =>
  a.bar.first === b.bar.first && a.bar.last === b.bar.last && a.bar.number === b.bar.number && a.byBeat === b.byBeat &&
  a.keys === b.keys && a.slots === b.slots && a.beat === b.beat && a.selected === b.selected && a.looped === b.looped && a.doubts === b.doubts && a.changed === b.changed && a.clashing === b.clashing &&
  a.onSelect === b.onSelect && a.show === b.show && a.held === b.held && a.under === b.under && a.word === b.word && a.onSeek === b.onSeek;

const BarView = memo(function BarView({ bar, byBeat, keys, slots, beat, selected, looped, doubts, changed, clashing, onSelect, show, held, under, word, onSeek }: BarProps) {
  // A beat with two chords takes two columns, so both can be read.
  const places = placesIn(bar.first, bar.last, (half) => byBeat.has(half) || half === selected);
  const columns = slots + places.length - (bar.last - bar.first);
  const written = places.filter((b) => byBeat.has(b));
  const change = keys.find((k) => k.beat > 0 && k.beat >= bar.first && k.beat < bar.last);
  // A bar where the chord does not change shows the one that goes on.
  const drawn = written.length ? written.map((b, i) => {
    const from = places.indexOf(b);
    return { chord: byBeat.get(b)!, from, to: i + 1 < written.length ? places.indexOf(written[i + 1]) : columns };
  }) : held ? [{ chord: held, from: 0, to: columns }] : [];
  return (
    <li className="measure">
      <div className={`bar${beat !== null ? " sounding" : ""}${looped ? " looped" : ""}`} style={{ gridTemplateColumns: `repeat(${columns}, 1fr)` }}>
        <span className="number" aria-hidden="true">{bar.number || ""}</span>
        {change && <span className="modulation">{keyName(change)}</span>}
        {places.map((b, i) => {
          const chord = byBeat.get(b);
          const name = chord && chordName(chord, keyAt(keys, b));
          const following = written.find((w) => w > b);
          const end = following === undefined ? columns : places.indexOf(following);
          const half = b % 1 !== 0;
          // Doubts are settled in the original, so only there they are marked.
          const sign = doubts && chord?.doubtful ? "?" : clashing.has(b) ? "!" : null;
          return (
            <button key={b} className={`beat${half ? " half" : ""}${b === beat ? " playing" : ""}${b === selected ? " selected" : ""}`} onClick={() => onSelect(b)}
              aria-label={`Compás ${bar.number}, pulso ${Math.floor(b) - bar.first + 1}${half ? " y medio" : ""}: ${name ? name + (sign === "?" ? ", por revisar" : "") + (changed.has(b) ? ", cambiado" : "") + (sign === "!" ? ", puede chocar con la voz" : "") : "sin cambio"}`}>
              {name && <span className="chord" style={{ "--room": (end - i) / columns, "--letters": name.length + (sign ? 1.4 : 0) } as React.CSSProperties}>
                <span className={changed.has(b) ? "changed" : ""}>{name}</span>{sign && <Sign of={sign} />}
              </span>}
            </button>
          );
        })}
        {written.length === 0 && <span className="same" aria-hidden="true">%</span>}
        {show !== "name" && drawn.filter(({ chord }) => chord.root !== null).map(({ chord, from, to }) => (
          <span key={from} className="drawing" style={{ left: `${(from / columns) * 100}%`, width: `${((to - from) / columns) * 100}%` }}>
            <Diagram instrument={show} chord={chord} musicalKey={keyAt(keys, chord.beat)} tight={to - from < columns} />
          </span>
        ))}
      </div>
      {under && (
        <p className="under">
          <i style={{ flexBasis: `${under.from * 100}%` }} />
          <span>{under.words.map(([start, , text]) => (
            <span key={start} className={start === word ? "on" : ""} title="Toca una palabra para ir a ella" onClick={() => onSeek(start)}>{text}</span>
          ))}</span>
        </p>
      )}
    </li>
  );
}, sameBar);
