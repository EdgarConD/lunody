import type { ReactNode } from "react";

/** The ways of seeing a song. Kept on each device, as what goes in each bar of the sheet. */
export const LOOKS = { chords: "Acordes", voice: "Voz" };
export type Look = keyof typeof LOOKS;
export const BARS = { name: "Nombre", piano: "Piano", guitar: "Guitarra" };
export type Bars = keyof typeof BARS;
/** Where the sheet has the lyrics, and how large the voice has them. */
export const PLACES = { bars: "En los compases", above: "Arriba" };
export type Place = keyof typeof PLACES;
export const LYRIC_SIZES = { small: "Normal", large: "Grande", huge: "Muy grande" };
export type LyricSize = keyof typeof LYRIC_SIZES;

interface Props<T extends string> { label: string; options: Record<T, string>; value: T; onChange: (value: T) => void }

/** A few options side by side, one of them chosen. */
export function Segments<T extends string>({ label, options, value, onChange }: Props<T>) {
  return (
    <div className="segments" role="group" aria-label={label}>
      {(Object.entries(options) as [T, string][]).map(([one, name]) => <button key={one} aria-pressed={one === value} onClick={() => onChange(one)}>{name}</button>)}
    </div>
  );
}

/** What a view shows in place of something the song does not have yet. */
export const Missing = ({ title, children }: { title: string; children: ReactNode }) => (
  <div className="missing"><h2>{title}</h2>{children}</div>
);
