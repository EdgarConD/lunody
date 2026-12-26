import { memo } from "react";
import { guitarShape, pitches } from "./guitar";
import { chordName, keyAt, noteName, type Chord, type Key, type KeyChange } from "./music";
import { Segments } from "./Looks";
import { KEYS, pianoHands } from "./piano";
import { tr, useTongue, type Text } from "./translate";

export type Instrument = "none" | "piano" | "guitar";

const CHOICES: Record<Instrument, Text> = { piano: "Piano", guitar: "Guitarra", none: "Ninguno" };

/** Kept on each device. */
export function savedInstrument(): Instrument {
  try {
    // Up to 0.31 it was called "diagrams" and started without any.
    const [found, old] = [localStorage.getItem("diagram"), localStorage.getItem("diagrams")];
    return found && Object.hasOwn(CHOICES, found) ? (found as Instrument) : old === "guitar" ? "guitar" : "piano";
  } catch {
    return "piano";
  }
}

export const InstrumentChoice = ({ instrument, disabled, onChange }: { instrument: Instrument; disabled?: boolean; onChange: (instrument: Instrument) => void }) => (
  <Segments label="Diagrama del acorde" options={CHOICES} value={instrument} disabled={disabled} onChange={onChange} />
);

interface Props { instrument: "piano" | "guitar"; current: Chord | undefined; next: Chord | undefined; keys: KeyChange[] }

/** How to play the chord that sounds and, smaller and paler, the one that follows where there is room for both. */
export const Diagrams = memo(function Diagrams({ instrument, current, next, keys }: Props) {
  useTongue();
  return (
    <div className="diagrams">
      {([["ahora", current], ["sigue", next]] as const).map(([when, chord]) => (
        <figure key={when} className={when === "sigue" ? "following" : ""}>
          <figcaption>{tr(when)}</figcaption>
          <Diagram instrument={instrument} chord={chord} musicalKey={keyAt(keys, chord?.beat ?? 0)} />
        </figure>
      ))}
    </div>
  );
});

interface DiagramProps { chord: Chord | undefined; musicalKey: Key; /** Only the stretch of the keyboard that is used, for where there is little room. */ tight?: boolean }

export const Diagram = ({ instrument, ...rest }: DiagramProps & { instrument: "piano" | "guitar" }) => (instrument === "piano" ? <Piano {...rest} /> : <Guitar {...rest} />);

const WHITE = [0, 2, 4, 5, 7, 9, 11];
const WIDE = 10; // units of the drawing that a white key takes
const TALL = 56;
const isWhite = (key: number) => WHITE.includes(key % 12);

function Piano({ chord, musicalKey, tight }: DiagramProps) {
  const hands = chord ? pianoHands(chord) : null;
  const pressed = new Set(hands ? [hands.bass, ...hands.chord] : []);
  const [first, last] = tight && hands ? [Math.min(...pressed) - 1, Math.max(...pressed) + 1] : [0, KEYS - 1];
  const keys = Array.from({ length: KEYS }, (_, key) => key).filter((key) => key >= first && key <= last);
  const whites = keys.filter(isWhite);
  const blacks = keys.filter((key) => !isWhite(key) && key > whites[0] && key < whites[whites.length - 1]);
  const name = (key: number) => noteName(key, chord, musicalKey);
  const label = chord && hands ? tr("{chord} en el piano: bajo {bass}, acorde {notes}", { chord: chordName(chord, musicalKey), bass: name(hands.bass), notes: hands.chord.map(name).join(" ") }) : tr("Piano sin acorde");
  return (
    <svg viewBox={`-0.5 -0.5 ${whites.length * WIDE + 1} ${TALL + 1}`} role="img" aria-label={label}>
      {whites.map((key, i) => (
        <g key={key} className={pressed.has(key) ? "note pressed" : "note"}>
          <rect x={i * WIDE} width={WIDE} height={TALL} rx="1" />
          {pressed.has(key) && <text x={(i + 0.5) * WIDE} y={TALL - 4.5}>{name(key)}</text>}
        </g>
      ))}
      {blacks.map((key) => {
        const x = whites.filter((white) => white < key).length * WIDE;
        return (
          <g key={key} className={pressed.has(key) ? "note black pressed" : "note black"}>
            <rect x={x - 3.5} width={7} height={TALL * 0.6} rx="0.8" />
            {pressed.has(key) && <text x={x} y={TALL * 0.6 - 4}>{name(key)}</text>}
          </g>
        );
      })}
    </svg>
  );
}

const FRETS = 4;
const GAP = 9; // units between strings
const FRET = 11;
const LEFT = 11;
const NUT = 9;

function Guitar({ chord, musicalKey }: DiagramProps) {
  const shape = chord ? guitarShape(chord) : null;
  const frets = shape?.frets ?? [];
  const pressed = frets.filter((fret) => fret !== null && fret > 0) as number[];
  const start = Math.max(0, ...pressed) > FRETS ? Math.min(...pressed) : 1;
  const [width, height] = [5 * GAP, FRETS * FRET];
  const middle = (fret: number) => NUT + (fret - start + 0.5) * FRET;
  const says = chord && shape
    ? tr("{chord} en la guitarra, desde la cuerda grave: {strings}", {
      chord: chordName(chord, musicalKey),
      strings: pitches(frets).map((pitch, i) => {
        if (pitch === null) return tr("no suena");
        const note = noteName(pitch, chord, musicalKey);
        return frets[i] ? tr("{note} en el traste {fret}", { note, fret: frets[i] }) : tr("{note} al aire", { note });
      }).join(tr(", ")),
    })
    : tr("Guitarra sin acorde");
  return (
    <svg viewBox={`0 0 ${LEFT + width + 6} ${NUT + height + 1}`} role="img" aria-label={says}>
      <path className="grid" d={[
        ...Array.from({ length: 6 }, (_, i) => `M${LEFT + i * GAP} ${NUT}v${height}`),
        ...Array.from({ length: FRETS + 1 }, (_, i) => `M${LEFT} ${NUT + i * FRET}h${width}`),
      ].join("")} />
      {start === 1 ? <path className="nut" d={`M${LEFT - 0.5} ${NUT}h${width + 1}`} /> : <text className="start" x={LEFT - 5.5} y={middle(start) + 2.3}>{start}</text>}
      {shape && frets.map((fret, i) => !fret && (
        <path key={i} className="mark" d={fret === 0 ? `M${LEFT + i * GAP - 2.2} 4.2a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0` : `M${LEFT + i * GAP - 2} 2.2l4 4m0 -4l-4 4`} />
      ))}
      {shape?.barre && <path className="barre" d={`M${LEFT + shape.barre.from * GAP} ${middle(shape.barre.fret)}H${LEFT + shape.barre.to * GAP}`} />}
      {shape?.fingers.map((finger, i) => finger !== null && (
        <g key={i} className="finger">
          <circle cx={LEFT + i * GAP} cy={middle(frets[i]!)} r="4" />
          <text x={LEFT + i * GAP} y={middle(frets[i]!) + 2.3}>{finger}</text>
        </g>
      ))}
    </svg>
  );
}
