import { parseChord, QUALITIES, same, type Named } from "./music";

/** Semitones of each open string, from the lowest one. 40 is E2. */
const STRINGS = [40, 45, 50, 55, 59, 64];
const HIGHEST = 11; // fret where the hand can start
const REACH = 3; // frets from the first finger to the last

/** One way of holding a chord. Each list goes from the lowest string: the fret, 0 if open and null if silent, and the finger, from 1 (index) to 4. */
export interface Shape { frets: (number | null)[]; fingers: (number | null)[]; barre: { fret: number; from: number; to: number } | null }

/** The ones everybody learns, where the search below would choose another. */
const LEARNT = `C x32010, C7 x32310, G 320003, G7 320001, Gmaj7 320002, G/B x20003, D/F# 200232, B7 x21202, Cm x35543, Cm7 x35343, C#m7 x46454, F#7 242322, F#m7 242222,
  Fmaj7 xx3210, Asus4 x02230, Esus4 022200, A7sus4 x02030, E7sus4 020200, Bm7b5 x2323x, Am7b5 x01213, C6 x32210`
  .split(",").map((entry) => {
    const [name, frets] = entry.trim().split(" ");
    return { chord: parseChord(name)!, frets: [...frets].map((fret) => (fret === "x" ? null : Number(fret))) };
  });

/** A comfortable way of playing the chord with its bass on the lowest string that sounds. Null for no chord, or when a hand cannot reach it. */
export function guitarShape(chord: Named): Shape | null {
  const { root, quality, bass } = chord;
  if (root === null) return null;
  const learnt = LEARNT.find((known) => same(known.chord, { root, quality, bass: bass === root ? null : bass }));
  if (learnt) return hold(learnt.frets);
  const steps = QUALITIES[quality][1];
  const low = bass ?? root;
  const notes = steps.map((step) => (root + step) % 12);
  const fifth = steps.includes(7) ? (root + 7) % 12 : null;
  // With four notes or more the fifth can go, and if it still does not fit, the root.
  const needed = steps.length > 3 ? notes.filter((note) => note !== fifth) : notes;
  return search(notes, needed, low, fifth) ?? search(notes, needed.filter((note) => note !== root), low, fifth);
}

function search(notes: number[], needed: number[], low: number, fifth: number | null): Shape | null {
  let best: Shape | null = null;
  let least = Infinity;
  const visit = (start: number, frets: (number | null)[], started: boolean) => {
    const string = frets.length;
    if (string === STRINGS.length) {
      const sounding = pitches(frets).filter((pitch) => pitch !== null);
      // Far up the neck, an open string can sound lower than the bass.
      if (sounding.length < 4 || Math.min(...sounding) < sounding[0] || !needed.every((note) => sounding.some((pitch) => pitch % 12 === note))) return;
      const shape = hold(frets);
      const cost = shape ? effort(shape, sounding, notes[1], fifth) : Infinity;
      if (cost < least) [best, least] = [shape, cost];
      return;
    }
    visit(start, [...frets, null], started);
    for (const fret of [0, ...Array.from({ length: REACH + 1 }, (_, i) => start + i)]) {
      const note = (STRINGS[string] + fret) % 12;
      if (started ? notes.includes(note) : note === low) visit(start, [...frets, fret], true);
    }
  };
  for (let start = 1; start <= HIGHEST; start++) visit(start, [], false);
  return best;
}

export const pitches = (frets: (number | null)[]) => frets.map((fret, string) => (fret === null ? null : STRINGS[string] + fret));

/** Which finger goes where, or null when four are not enough. */
export function hold(frets: (number | null)[]): Shape | null {
  const pressed = frets.flatMap((fret, string) => (fret ? [{ fret, string }] : [])).sort((a, b) => a.fret - b.fret || a.string - b.string);
  const fingers: (number | null)[] = frets.map(() => null);
  if (!pressed.length) return { frets, fingers, barre: null };
  const { fret } = pressed[0];
  const first = pressed.filter((p) => p.fret === fret);
  const [from, to] = [first[0].string, first[first.length - 1].string];
  const higher = pressed.slice(first.length);
  const span = pressed[pressed.length - 1].fret - fret;
  const beside = to - from === first.length - 1;
  // The index lies across the strings when the others are busy further up, and only if no open string would be silenced.
  const lies = first.length > 1 && frets.slice(from, to + 1).every((f) => f !== 0) && (pressed.length > 4 || first.length > 3 || (higher.length > 0 && (beside || span > 1 || first.length > 2)));
  const rest = lies ? higher : pressed.slice(1);
  if (rest.length > 3) return null;
  for (const { string } of lies ? first : first.slice(0, 1)) fingers[string] = 1;
  let last = 1;
  rest.forEach((p, i) => {
    // One finger for each fret, as long as enough are left for the strings to come.
    last = Math.max(last + 1, Math.min(1 + p.fret - fret, 5 - (rest.length - i)));
    fingers[p.string] = last;
  });
  return { frets, fingers, barre: lies ? { fret, from, to } : null };
}

/** How hard a shape is to play and how far its sound is from the usual one. Only the order matters. */
function effort({ frets, fingers, barre }: Shape, sounding: number[], second: number, fifth: number | null): number {
  const pressed = frets.flatMap((fret, string) => (fret ? [string] : []));
  const at = pressed.map((string) => frets[string]!);
  const [low, high] = at.length ? [Math.min(...at), Math.max(...at)] : [0, 0];
  const heard = frets.flatMap((fret, string) => (fret === null ? [] : [string]));
  const [bottom, top] = [heard[0], heard[heard.length - 1]];
  const silent = top - bottom + 1 - heard.length;
  const open = heard.filter((string) => frets[string] === 0);
  const among = open.filter((string) => string > pressed[0] && string < pressed[pressed.length - 1]).length;
  const gap = sounding[1] - sounding[0];
  return new Set(fingers.filter((finger) => finger !== null)).size * 0.9
    + (barre ? 1.1 : 0)
    + Math.max(0, low - 1) * 0.5
    + (high - low) * 0.6 + (high - low === REACH ? (low < 4 ? 2.5 : 1.25) : 0)
    + silent * 4 // strings to silence between others that sound
    + bottom * 0.9 + (5 - top) * 1.6 + (6 - heard.length) * 0.3
    + among * 1.5 + (low > 2 ? open.length * 1.5 : 0) // open strings among the fingers, or far from the hand
    + (gap <= 3 ? 2.5 : gap <= 5 ? 1.3 : 0) // muddy so low
    + (sounding.filter((pitch) => pitch % 12 === second).length > 1 ? 0.5 : 0)
    + (fifth !== null && !sounding.some((pitch) => pitch % 12 === fifth) ? 2.5 : 0);
}
