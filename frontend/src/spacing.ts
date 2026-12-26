/** A stretch of a bar, in columns: a chord with its drawing, or what comes before it. */
export interface Stretch { from: number; to: number; drawn: boolean }

/** The least a drawing can take and still be read, in pixels: in a narrower one the names of the keys or the numbers of the fingers are too small. On a small screen the drawings are lower, so they fill less. */
export const LEAST = { piano: { large: 115, small: 84 }, guitar: { large: 84, small: 72 } } as const;

/**
 * How much of the bar each of its columns takes, as shares that add up to 1. As in printed music, a chord that lasts one beat gets as much room as
 * one that lasts three, because its drawing needs it all the same. Without drawings all the columns are equal.
 */
export function shares(columns: number, stretches: Stretch[]): number[] {
  const drawn = stretches.filter((s) => s.drawn).length;
  const out = Array<number>(columns).fill(1 / columns);
  if (!drawn) return out;
  let rest = 1;
  const fill = ({ from, to }: Stretch, share: number) => out.fill(share / (to - from), from, to);
  for (const one of stretches.filter((s) => !s.drawn)) {
    const share = Math.min((one.to - one.from) / columns, 1 / stretches.length);
    fill(one, share);
    rest -= share;
  }
  for (const one of stretches.filter((s) => s.drawn)) fill(one, rest / drawn);
  return out;
}

/** The share of the bar that its smallest drawing gets, or 1 if it has none. */
export function smallest(columns: number, stretches: Stretch[]): number {
  const out = shares(columns, stretches);
  return Math.min(1, ...stretches.filter((s) => s.drawn).map(({ from, to }) => out.slice(from, to).reduce((sum, share) => sum + share, 0)));
}

/**
 * How many places of the line each bar takes. The bars go in groups of `line`, one per line. A group where some drawing would get less than `least`
 * is written in two lines, or one bar per line, so the phrases still start where they did.
 */
export function spans(needs: number[], line: number, width: number, least: number): number[] {
  return needs.map((_, i) => {
    const group = needs.slice(i - (i % line), i - (i % line) + line);
    let span = 1;
    while (span < line && Math.min(...group) * (width / line) * span < least) span *= 2;
    return span;
  });
}

/** Where a share of the beats falls, from 0 to 1, in a bar whose columns are not equal. */
export const placeOf = (columns: number[], column: number) => columns.slice(0, column).reduce((sum, share) => sum + share, 0);
