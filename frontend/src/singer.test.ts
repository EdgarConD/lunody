import { expect, test } from "vitest";
import { Octave, strokes, type Point } from "./singer";
import type { SungNote } from "./music";

const notes = [{ start: 1, end: 2, note: 69 }, { start: 2, end: 3, note: 60 }, { start: 4, end: 5, note: 72 }];
/** Sings a note every 16 ms from a second on. */
const sing = (heard: (number | null)[], from: number, song: SungNote[] = notes, octave = new Octave(), line: Point[] = []) =>
  heard.reduce<Point[]>((all, one, i) => octave.follow(all, song, from + i * 0.016, one), line);

test("any octave is in tune, and the line is drawn beside the note", () => {
  const sung = [57.4, 81.2, 66, 70.5].map((heard) => sing([heard], 1.5)[0]);
  expect(sung.map((p) => [Number(p.note!.toFixed(1)), p.good])).toEqual([[69.4, true], [69.2, true], [66, false], [70.5, false]]);
  expect(sing([57], 3.5)[0].good).toBe(false); // nobody sings there
});

test("a run up or down is drawn as it is sung, however far it goes from the note", () => {
  const run = [57, 57, 55, 53, 52, 50, 48, 47, 45, 48, 52, 57];
  expect(sing(run, 1.2).map((p) => p.note! - 12)).toEqual(run);
});

test("someone who changes octave is followed, and what was just drawn goes with them", () => {
  const octave = new Octave();
  const low = sing(Array(40).fill(57), 1, notes, octave);
  const high = sing(Array(18).fill(69), 1.64, notes, octave, low);
  expect(high.at(-1)!.note).toBe(81); // not at once
  const line = sing(Array(30).fill(69), 1.1, [{ start: 0, end: 9, note: 69 }], octave, []);
  expect(new Set(line.map((p) => p.note))).toEqual(new Set([69]));
});

test("a note can come a little late", () => {
  expect(sing([57], 2.05)[0].good).toBe(true);
  expect(sing([57], 2.2)[0].good).toBe(false);
});

test("after a jump back the line starts again from there", () => {
  const octave = new Octave();
  const line = [1, 1.5, 2].reduce<Point[]>((all, time) => octave.follow(all, notes, time, 57), []);
  expect(octave.follow(line, notes, 1.2, 57).map((p) => p.time)).toEqual([1, 1.2]);
});

test("the line is cut in silences and not in consonants, changes color without a gap, and leaves out what is too brief", () => {
  const line = (all: [number | null, boolean][]) => all.map(([note, good], i): Point => ({ time: i / 50, note, good }));
  const no: [null, boolean] = [null, false];
  const parts = strokes(line([[60, true], [60, true], no, no, [60, true], [61.5, false], [61, false], no, no, no, no, no, [62, true], [62, true], [70, true], no, no, no, no, no, [50, true]]));
  expect(parts.map((p) => [p.good, p.points.map((one) => Math.round(one.time * 50))])).toEqual([[true, [0, 1, 4]], [false, [4, 5, 6]], [true, [12, 13, 14]]]);
});
