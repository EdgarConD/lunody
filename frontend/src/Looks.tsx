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

const ICONS = {
  piano: <path d="M3 5h18v14H3zM9 13v6M15 13v6M7.5 5h3v8h-3zM13.5 5h3v8h-3z" />,
  guitar: <><path d="M13.7 10.3c-1.5-1.5-3.8-1.5-5-.3-.8.8-.7 1.7-1.7 2.3s-2.2.5-3.2 1.5c-1.8 1.8-1.5 4.4.1 6s4.2 1.9 6 .1c1-1 .9-2.2 1.5-3.2s1.5-.9 2.3-1.7c1.2-1.2 1.5-3.2 0-4.7zM13 11l6-6M17.5 3.5l3 3" /><circle cx="9.8" cy="14.2" r="1.1" /></>,
  above: <path className="solid" d="M3 4h18v16H3zM3 4h18v6H3z" />,
  bars: <path d="M3 4h18v16H3zM12 4v16M3 12h18" />,
  hidden: <path d="M2.5 12S6 6 12 6s9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6zM4.5 4l15 16" />,
  small: <path d="M9 17l3-8 3 8M10 14.4h4" />,
  large: <path d="M6.7 18.5L12 5l5.3 13.5M8.5 14.2h7" />,
  huge: <path d="M3.5 21L12 2l8.5 19M6.3 15h11.4" />,
  edit: <path d="M4 20l1-4.5L16.5 4 20 7.5 8.5 19zM14 6.5l3.5 3.5" />,
  repeat: <path d="M4 11V9a3 3 0 0 1 3-3h12M16 3l3 3-3 3M20 13v2a3 3 0 0 1-3 3H5M8 21l-3-3 3-3" />,
} as const;
export type IconName = keyof typeof ICONS;
export const Icon = ({ name }: { name: IconName }) => <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>;

interface Props<T extends string> { label: Text; options: Record<T, Text>; value: T | null; disabled?: boolean; onChange: (value: T) => void;
  /** What is seen in place of the names, which can then be read by staying over it. */
  icons?: Record<T, IconName> }

/** A few options side by side, one of them chosen. */
export function Segments<T extends string>({ label, options, value, disabled, onChange, icons }: Props<T>) {
  return (
    <div className="segments" role="group" aria-label={tr(label)}>
      {(Object.entries(options) as [T, Text][]).map(([one, name]) => (
        <button key={one} aria-pressed={one === value} disabled={disabled} aria-label={icons && tr(name)} title={icons && tr(name)} onClick={() => onChange(one)}>{icons ? <Icon name={icons[one]} /> : tr(name)}</button>
      ))}
    </div>
  );
}

/** A line of the options: what it is and, beside it, how to change it. What cannot be changed now stays in its place, turned off, so that nothing moves. `now` says in words what the drawings beside it have chosen. */
export const Option = ({ name, now, children }: { name: Text; now?: Text; children: ReactNode }) => (
  <div className="option"><span>{tr(name)}{now && <small>{tr(now)}</small>}</span><div>{children}</div></div>
);

/** What a view shows in place of something the song does not have yet. */
export const Missing = ({ title, drawing, children }: { title: string; drawing?: ReactNode; children: ReactNode }) => (
  <div className="missing">{drawing}<h2>{title}</h2>{children}</div>
);
