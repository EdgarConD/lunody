import { memo, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { Diagram } from "./Diagrams";
import type { Bars } from "./Looks";
import { wordsUnder, type Line, type Word } from "./lyrics";
import { useTurns } from "./motion";
import { chordName, keyAt, keyName, lastAtOrBefore, placesIn, pulseName, type Bar, type Chord, type KeyChange } from "./music";
import { Sign, Star } from "./Sign";
import { LEAST, placeOf, shares, smallest, spans, type Stretch } from "./spacing";
import { tr, useTongue } from "./translate";

interface Props {
  bars: Bar[]; chords: Chord[]; keys: KeyChange[]; beatsPerBar: number; beat: number; selected: number | null;
  loop: { from: number; to: number } | null; playing: boolean; doubts: boolean; changed: Set<number>; clashing: Set<number>;
  /** The beats of the ideas that carry a star. */
  ideas: number[]; onSelect: (beat: number) => void;
  /** Only the names of the chords, or how to play them too. */
  show: Bars;
  /** The words to write under the bars, if any, and the start of the one that is sung. */
  lines: Line[]; beats: number[]; word: number | null; onSeek: (time: number) => void;
}

const NONE = { from: 0, words: [] };

export function Sheet({ bars, chords, keys, beatsPerBar, beat, selected, loop, playing, doubts, changed, clashing, ideas, onSelect, show, lines, beats, word, onSeek }: Props) {
  const list = useRef<HTMLOListElement>(null);
  const byBeat = useMemo(() => new Map(chords.map((c) => [c.beat, c])), [chords]);
  const names = useMemo(() => new Map(chords.map((c) => [c.beat, chordName(c, keyAt(keys, c.beat))])), [chords, keys]);
  const under = useMemo(() => (lines.length ? wordsUnder(bars, beats, lines) : null), [bars, beats, lines]);
  const here = bars.findIndex((b) => beat >= b.first && beat < b.last);
  useTurns(list, names, here);
  const target = selected === null ? here : bars.findIndex((b) => selected >= b.first && selected < b.last);

  const [{ line, width, screen }, setRoom] = useState<{ line: number; width: number; screen: "large" | "small" }>({ line: 4, width: 0, screen: "large" });
  useLayoutEffect(() => {
    const sheet = list.current!;
    const watch = new ResizeObserver(() => {
      const { paddingLeft, paddingRight } = getComputedStyle(sheet);
      const upTo = (limit: number) => matchMedia(`(max-width: ${limit}px)`).matches; // style.css has the same limits
      setRoom({ line: upTo(760) ? 2 : 4, width: sheet.clientWidth - parseFloat(paddingLeft) - parseFloat(paddingRight), screen: upTo(900) ? "small" : "large" });
    });
    watch.observe(sheet);
    return () => watch.disconnect();
  }, []);
  const wide = useMemo(() => {
    if (show === "name" || !width) return bars.map(() => 1);
    const needs = bars.map((bar) => {
      const { columns, stretches } = columnsOf(bar, byBeat, Math.max(beatsPerBar, bar.last - bar.first), null);
      return smallest(columns, stretches);
    });
    return spans(needs, line, width, LEAST[show][screen]);
  }, [bars, byBeat, beatsPerBar, show, line, width, screen]);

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
        <BarView key={bar.first} span={wide[i]} ends={(i % line + 1) * wide[i] % line === 0} bar={bar} byBeat={byBeat} doubts={doubts} changed={changed} clashing={clashing} idea={ideas.find((b) => b >= bar.first && b < bar.last)} keys={keys} slots={Math.max(beatsPerBar, bar.last - bar.first)}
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

/** The beats of a bar that take a column, and which columns go with each chord. A beat with two chords takes two, so both can be read. */
function columnsOf(bar: Bar, byBeat: Map<number, Chord>, slots: number, selected: number | null) {
  const places = placesIn(bar.first, bar.last, (half) => byBeat.has(half) || half === selected);
  const columns = slots + places.length - (bar.last - bar.first);
  const written = places.filter((b) => byBeat.has(b));
  const starts = written.map((b) => places.indexOf(b));
  const stretches: Stretch[] = starts.map((from, i) => ({ from, to: starts[i + 1] ?? columns, drawn: byBeat.get(written[i])!.root !== null }));
  if (starts[0] > 0) stretches.unshift({ from: 0, to: starts[0], drawn: false });
  return { places, columns, written, stretches };
}

interface BarProps {
  /** How many places of the line it takes, and whether it is the last one of the line. */
  span: number; ends: boolean;
  bar: Bar; byBeat: Map<number, Chord>; keys: KeyChange[]; slots: number; beat: number | null; selected: number | null;
  looped: boolean; doubts: boolean; changed: Set<number>; clashing: Set<number>; idea: number | undefined; onSelect: (beat: number) => void;
  show: Bars; held: Chord | undefined; under: { from: number; words: Word[] } | null; word: number | null; onSeek: (time: number) => void;
}

const sameBar = (a: BarProps, b: BarProps) =>
  a.span === b.span && a.ends === b.ends && a.bar.first === b.bar.first && a.bar.last === b.bar.last && a.bar.number === b.bar.number && a.byBeat === b.byBeat &&
  a.keys === b.keys && a.slots === b.slots && a.beat === b.beat && a.selected === b.selected && a.looped === b.looped && a.doubts === b.doubts && a.changed === b.changed && a.clashing === b.clashing && a.idea === b.idea &&
  a.onSelect === b.onSelect && a.show === b.show && a.held === b.held && a.under === b.under && a.word === b.word && a.onSeek === b.onSeek;

const BarView = memo(function BarView({ span, ends, bar, byBeat, keys, slots, beat, selected, looped, doubts, changed, clashing, idea, onSelect, show, held, under, word, onSeek }: BarProps) {
  useTongue();
  const { places, columns, written, stretches } = columnsOf(bar, byBeat, slots, selected);
  const room = shares(columns, show === "name" ? [] : stretches);
  const upTo = (column: number) => placeOf(room, column);
  const change = keys.find((k) => k.beat > 0 && k.beat >= bar.first && k.beat < bar.last);
  // A bar where the chord does not change shows the one that goes on.
  const drawn = written.length ? stretches.filter((s) => s.drawn).map(({ from, to }) => ({ chord: byBeat.get(places[from])!, from, to }))
    : held && held.root !== null ? [{ chord: held, from: 0, to: columns }] : [];
  return (
    <li className={`measure${ends ? " ends" : ""}`} style={{ gridColumn: `span ${span}` }}>
      <div className={`bar${beat !== null ? " sounding" : ""}${looped ? " looped" : ""}`} style={{ gridTemplateColumns: room.map((share) => `minmax(0, ${share * 100}fr)`).join(" ") }}>
        <span className="number" aria-hidden="true">{bar.number || ""}</span>
        {idea !== undefined && <button className="try" onClick={() => onSelect(idea)} aria-label={tr("Ver una idea para el compás {bar}", { bar: bar.number })} title={tr("Una idea para probar")}><Star /></button>}
        {change && <span className="modulation">{keyName(change)}</span>}
        {places.map((b, i) => {
          const chord = byBeat.get(b);
          const name = chord && chordName(chord, keyAt(keys, b));
          const following = written.find((w) => w > b);
          const end = following === undefined ? columns : places.indexOf(following);
          const half = b % 1 !== 0;
          // Doubts are settled in the original, so only there they are marked.
          const sign = doubts && chord?.doubtful ? "?" : clashing.has(b) ? "!" : null;
          const said = name ? [name, sign === "?" && tr("por revisar"), changed.has(b) && tr("cambiado"), sign === "!" && tr("puede chocar con la voz")].filter(Boolean).join(tr(", ")) : tr("sin cambio");
          return (
            <button key={b} data-beat={b} className={`beat${half ? " half" : ""}${b === beat ? " playing" : ""}${b === selected ? " selected" : ""}`} onClick={() => onSelect(b)}
              aria-label={tr("Compás {bar}, {pulse}: {chord}", { bar: bar.number, pulse: pulseName(b, bar.first), chord: said })}>
              {name && <span className="chord" style={{ "--room": upTo(end) - upTo(i), "--letters": name.length + (sign ? 1.4 : 0) } as React.CSSProperties}>
                <span className={changed.has(b) ? "changed" : ""}>{name}</span>{sign && <Sign of={sign} />}
              </span>}
            </button>
          );
        })}
        {written.length === 0 && <span className="same" aria-hidden="true">%</span>}
        {show !== "name" && drawn.map(({ chord, from, to }) => (
          <span key={from} className="drawing" style={{ left: `${upTo(from) * 100}%`, width: `${(upTo(to) - upTo(from)) * 100}%` }}>
            <Diagram instrument={show} chord={chord} musicalKey={keyAt(keys, chord.beat)} tight={to - from < columns} />
          </span>
        ))}
      </div>
      {under && (
        <p className="under">
          <i style={{ flexBasis: `${upTo(places.indexOf(bar.first + Math.round(under.from * (bar.last - bar.first)))) * 100}%` }} />
          <span>{under.words.map(([start, , text]) => (
            <span key={start} className={start === word ? "on" : ""} title={tr("Toca una palabra para ir a ella")} onClick={() => onSeek(start)}>{text}</span>
          ))}</span>
        </p>
      )}
    </li>
  );
}, sameBar);
