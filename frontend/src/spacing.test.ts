import { expect, test } from "vitest";
import { placeOf, shares, smallest, spans, type Stretch } from "./spacing";

const chords = (...lengths: number[]): Stretch[] => lengths.map((length, i) => {
  const from = lengths.slice(0, i).reduce((sum, one) => sum + one, 0);
  return { from, to: from + length, drawn: true };
});
const sum = (list: number[]) => list.reduce((all, one) => all + one, 0);

test("a chord of one beat gets as much room as one of three", () => {
  const columns = shares(4, chords(3, 1));
  expect(placeOf(columns, 3)).toBeCloseTo(0.5);
  expect(sum(columns)).toBeCloseTo(1);
  expect(smallest(4, chords(2, 1, 1))).toBeCloseTo(1 / 3);
});

test("what comes before the first chord takes no more than its beats, and never crowds it out", () => {
  const late = (beats: number): Stretch[] => [{ from: 0, to: beats, drawn: false }, { from: beats, to: 4, drawn: true }];
  expect(placeOf(shares(4, late(1)), 1)).toBeCloseTo(0.25);
  expect(smallest(4, late(3))).toBeCloseTo(0.5);
});

test("without drawings the beats are equal and nothing needs more room", () => {
  expect(shares(4, [])).toEqual([0.25, 0.25, 0.25, 0.25]);
  expect(smallest(4, [{ from: 0, to: 4, drawn: false }])).toBe(1);
});

test("only the groups of bars with too many chords are written in more lines", () => {
  const needs = [1, 0.5, 1, 1, 1, 1 / 4, 1, 1, 1, 1 / 3];
  expect(spans(needs, 4, 1172, 115)).toEqual([1, 1, 1, 1, 2, 2, 2, 2, 2, 2]);
  expect(spans(needs, 4, 1172, 84)).toEqual([1, 1, 1, 1, 2, 2, 2, 2, 1, 1]);
  expect(spans([1, 0.5, 1, 1], 2, 350, 115)).toEqual([2, 2, 1, 1]); // a phone has two bars per line
  expect(spans([0.1], 4, 400, 115)).toEqual([4]); // one bar per line is as far as it goes
});
