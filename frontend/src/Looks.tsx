import type { ReactNode } from "react";
import { tr, type Text } from "./translate";

/** The ways of seeing a song. Kept on each device, as what goes in each bar of the sheet. */
export const LOOKS = { chords: "Acordes", voice: "Voz" } as const;
export type Look = keyof typeof LOOKS;
export const BARS = { name: "Nombre", piano: "Piano", guitar: "Guitarra" } as const;
export type Bars = keyof typeof BARS;
/** Where the sheet has the lyrics, and how large the voice has them. */
export const PLACES = { bars: "En compases", above: "Arriba" } as const;
export type Place = keyof typeof PLACES;
export const LYRIC_SIZES = { small: "Normal", large: "Grande", huge: "Enorme" } as const;
export type LyricSize = keyof typeof LYRIC_SIZES;

interface Props<T extends string> { label: Text; options: Record<T, Text>; value: T; disabled?: boolean; onChange: (value: T) => void }

/** A few options side by side, one of them chosen. */
export function Segments<T extends string>({ label, options, value, disabled, onChange }: Props<T>) {
  return (
    <div className="segments" role="group" aria-label={tr(label)}>
      {(Object.entries(options) as [T, Text][]).map(([one, name]) => <button key={one} aria-pressed={one === value} disabled={disabled} onClick={() => onChange(one)}>{tr(name)}</button>)}
    </div>
  );
}

/** A line of the options: what it is and, beside it, how to change it. What cannot be changed now stays in its place, turned off, so that nothing moves. */
export const Option = ({ name, children }: { name: Text; children: ReactNode }) => (
  <div className="option"><span>{tr(name)}</span><div>{children}</div></div>
);

/** What a view shows in place of something the song does not have yet. */
export const Missing = ({ title, drawing, children }: { title: string; drawing?: ReactNode; children: ReactNode }) => (
  <div className="missing">{drawing}<h2>{title}</h2>{children}</div>
);
