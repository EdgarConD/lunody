import { expect, test } from "vitest";
import { rewritten, turnAt } from "./motion";

test("only the chords that change turn over", () => {
  const before = new Map([[0, "C"], [4, "Am"], [8, "F"], [12, "G"]]);
  const now = new Map([[0, "Cmaj7"], [4, "Am"], [8, "F"], [10, "Db7"]]);
  expect([...rewritten(before, now)]).toEqual([0, 10]);
  expect(rewritten(now, new Map(now)).size).toBe(0);
});

test("the change starts at the bar that sounds and the last bars do not wait long", () => {
  expect(turnAt(5, 5)).toBe(0);
  expect(turnAt(6, 5)).toBe(turnAt(4, 5));
  expect(turnAt(200, 5)).toBeLessThan(400);
});
