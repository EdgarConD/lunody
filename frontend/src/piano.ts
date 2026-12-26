import { QUALITIES, type Named } from "./music";

/** Keys from the C where the drawing starts: a C to the G two and a half octaves up. */
export const KEYS = 32;
const CENTER = 18.5; // where the right hand stays, so it moves little from one chord to the next
const RUB = 9; // two notes side by side in the same hand
const NO_FIFTH = 4;

export interface Hands { bass: number; chord: number[] }

/**
 * How a pianist would share the chord: the bass in the left hand, which is what makes an inversion, and the rest close together in the right one.
 * With four notes or more the right hand leaves out the one the bass already has. Null for no chord.
 */
export function pianoHands({ root, quality, bass }: Named): Hands | null {
  if (root === null) return null;
  const low = bass ?? root;
  const steps = QUALITIES[quality][1];
  const all = steps.map((step) => (root + step) % 12);
  const notes = all.length > 3 ? all.filter((note) => note !== low) : all;
  const fifth = steps.includes(7) ? (root + 7) % 12 : null;
  const choices = [{ notes, cost: 0 }];
  // C13 and C7#11 are played without the fifth, which would rub against what gives them their name.
  if (notes.length > 3 && fifth !== null) choices.push({ notes: notes.filter((note) => note !== fifth), cost: NO_FIFTH });
  let best = { chord: notes, cost: Infinity };
  for (const { notes, cost } of choices) {
    for (const chord of spread(notes, low)) {
      const total = cost + awkwardness(chord, low);
      if (total < best.cost) best = { chord, cost: total };
    }
  }
  return { bass: low, chord: best.chord };
}

/** Every way of placing the notes on the keys above the bass, from low to high. */
function spread(notes: number[], low: number): number[][] {
  let ways: number[][] = [[]];
  for (const note of notes) {
    const keys = [note, note + 12, note + 24].filter((key) => key > low && key < KEYS);
    ways = ways.flatMap((way) => keys.map((key) => [...way, key]));
  }
  return ways.map((way) => way.sort((a, b) => a - b));
}

function awkwardness(chord: number[], low: number): number {
  const rubs = chord.filter((key, i) => chord[i + 1] - key === 1).length;
  const span = chord[chord.length - 1] - chord[0];
  const middle = chord.reduce((sum, key) => sum + key, 0) / chord.length;
  return rubs * RUB + Math.max(0, span - 12) * 3 + span * 0.1 + (chord[0] - low < 3 ? 3 : 0) + Math.abs(middle - CENTER) * 0.5;
}
