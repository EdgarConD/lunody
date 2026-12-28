import { useRef, type ReactNode } from "react";
import { RANK, useTurn } from "./turn";
import type { Kind } from "./work";

/**
 * What the rabbit does. It hears the voice, plays while the chords are looked for, fills its ears with what is downloaded and hops when a song is ready;
 * it looks out where there is an idea for a chord, greets whoever has no songs yet, and lets its ears fall when it found nothing.
 */
export type Mood = "listens" | "plays" | "fills" | "hops" | "peeks" | "greets" | "droops";

/** What it does while the app looks for something in a song. */
export const moodFor = ({ kind }: { kind: Kind }): Mood => (kind === "chords" ? "plays" : "listens");

interface EarProps { side: "left" | "right"; top?: number; tall?: number; pivot?: number; hollow?: number; deep?: number }

/** An ear, tilted from where it meets the head, with its inside drawn twice: empty, and the color that fills it. */
export function Ear({ side, top = 4, tall = 38, pivot = 40, hollow = 10, deep = 24 }: EarProps) {
  const [x, at, tilt] = side === "left" ? [15.5, 22, -9] : [34.5, 42, 9];
  const inside = { x: x + 4.1, y: hollow, width: 5.8, height: deep, rx: 2.9 };
  return (
    <g className={`ear ${side}`}>
      <g transform={`rotate(${tilt} ${at} ${pivot})`}>
        <rect className="fur" x={x} y={top} width="14" height={tall} rx="7" />
        <rect className="hollow" {...inside} />
        <rect className="lit" {...inside} />
      </g>
    </g>
  );
}

export const Face = () => (
  <g className="front">
    <g className="eyes"><g className="gaze">
      <g className="open-eyes"><circle cx="25.5" cy="43" r="2.5" /><circle cx="38.5" cy="43" r="2.5" /></g>
      <path className="glad" d="M22.5 44.5Q25.5 40.5 28.5 44.5M35.5 44.5Q38.5 40.5 41.5 44.5" />
    </g></g>
    <path className="smile" d="M29.5 49.5Q32 52 34.5 49.5" />
    <path className="flat" d="M29.5 50.5H34.5" />
  </g>
);

const KEYS = [0, 1, 2, 3, 4];
/** With its hands on the keys: one and then the other, each with the key that sounds under it. */
const AtThePiano = () => (
  <>
    {(["left", "right"] as const).map((side) => <Ear key={side} side={side} top={1} tall={30} pivot={27} hollow={5.5} deep={21} />)}
    {[...KEYS.map((i) => [i, "key"] as const), [1, "key pressed left"] as const, [3, "key pressed right"] as const].map(([i, name]) => <rect key={name + i} className={name} x={4 + i * 11.2} y="44" width="9.6" height="18.5" rx="1.6" />)}
    <ellipse className="around" cx="32" cy="30.5" rx="18.9" ry="15.2" />
    <ellipse className="fur" cx="32" cy="30" rx="16.8" ry="13" />
    <g transform="translate(2.24 -13) scale(0.93)"><Face /></g>
    {([["left", 14.5], ["right", 38.5]] as const).map(([side, x]) => <rect key={side} className={`hand ${side}`} x={x} y="39.5" width="11" height="13.5" rx="5.5" />)}
  </>
);

interface Props {
  mood: Mood;
  /** How full its ears are, from 0 to 1. */
  part?: number;
  /** It looks to its side, where there is something to do. */
  turned?: boolean;
  rank?: number;
  /** It is seen to come from the place where it was, and to go to the next one. */
  hops?: boolean;
  /** What is here while the rabbit is in another place. */
  instead?: ReactNode;
}

/** The rabbit of the app. style.css moves the parts of the drawing. */
export function Bunny({ mood, part = 1, turned = false, rank = RANK.page, hops = false, instead = null }: Props) {
  const drawing = useRef<SVGSVGElement>(null);
  if (!useTurn(rank, drawing, hops)) return instead;
  return (
    <svg ref={drawing} key={mood} className={`bunny ${mood}${turned ? " turned" : ""}`} viewBox="0 0 64 64" aria-hidden="true" style={{ "--part": part } as React.CSSProperties}>
      {mood === "plays" ? <AtThePiano /> : (
        <g className="body">
          <Ear side="left" /><Ear side="right" />
          <ellipse className="fur" cx="32" cy="45" rx="18" ry="15" />
          <Face />
        </g>
      )}
    </svg>
  );
}
