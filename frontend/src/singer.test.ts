import { expect, test } from "vitest";
import { follow, pitchOf, strokes, type Point } from "./singer";

/** A voice: a fundamental with its harmonics. */
const tone = (note: number, rate: number, level = 0.2) => {
  const pitch = 440 * 2 ** ((note - 69) / 12);
  return Float32Array.from({ length: 2048 }, (_, i) => level * [1, 2, 3, 4, 5].reduce((sum, h) => sum + Math.sin((2 * Math.PI * pitch * h * i) / rate + h) / h, 0));
};

test.each([44100, 48000])("the pitch of a voice is found at %i Hz", (rate) => {
  for (let note = 42; note <= 81; note += 0.5) expect(pitchOf(tone(note, rate), rate), `${note}`).toBeCloseTo(note, 1);
});

test("silence and noise have no pitch", () => {
  let seed = 1;
  const noise = Float32Array.from({ length: 2048 }, () => ((seed = (seed * 16807) % 2147483647) / 2147483647 - 0.5) * 0.4);
  expect([pitchOf(new Float32Array(2048), 48000), pitchOf(tone(60, 48000, 0.002), 48000), pitchOf(noise, 48000)]).toEqual([null, null, null]);
});

const notes = [{ start: 1, end: 2, note: 69 }, { start: 3, end: 4, note: 72 }];

test("any octave is in tune, and the line is drawn beside the note", () => {
  const sung = [57.4, 81.2, 66, 70.5].map((heard) => follow([], notes, 1.5, heard)[0]);
  expect(sung.map((p) => [Number(p.note!.toFixed(1)), p.good])).toEqual([[69.4, true], [69.2, true], [66, false], [70.5, false]]);
  expect(follow([], notes, 2.5, 57)[0].good).toBe(false); // nobody sings there
});

test("after a jump back the line starts again from there", () => {
  const line = [1, 1.5, 2].reduce<Point[]>((all, time) => follow(all, notes, time, 57), []);
  expect(follow(line, notes, 1.2, 57).map((p) => p.time)).toEqual([1, 1.2]);
});

test("the line is cut in silences and leaps, and changes color without a gap", () => {
  const point = (time: number, note: number | null, good = true): Point => ({ time, note, good });
  const parts = strokes([point(0, 60), point(0.1, 60), point(0.2, 61.5, false), point(0.3, null, false), point(0.4, 62), point(0.5, 70)]);
  expect(parts.map((p) => [p.good, p.points.map((one) => one.time)])).toEqual([[true, [0, 0.1]], [false, [0.1, 0.2]], [true, [0.4]], [true, [0.5]]]);
});
