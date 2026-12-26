import { expect, test } from "vitest";
import { chordsOver, lineAt, progress, sizeOf, textOf, widthOf, wordAt, type Line, type Lyrics } from "./lyrics";

const first: Line = [[10, 10.4, "Sol "], [10.4, 11, "y "], [11, 12, "mar"]];
const second: Line = [[13, 14, "離"], [20, 21, "別"]];
const lines = [first, second];

test("the line that is sung is shown, and the next one in a long pause", () => {
  expect([0, 9, 10.2, 12.5, 12.99].map((t) => lineAt(lines, t))).toEqual([0, 0, 0, 0, 0]);
  expect([13, 16, 30].map((t) => lineAt(lines, t))).toEqual([1, 1, 1]);
  expect(lineAt([first, [[40, 41, "luz"]]], 13.6)).toBe(1);
});

test("a word lights up only while it is sung", () => {
  expect([9.9, 10, 10.5, 11.99, 12].map((t) => wordAt(first, t))).toEqual([-1, 0, 1, 2, -1]);
});

test("each chord goes over the word where it changes", () => {
  const changes = [{ start: 0, name: "C" }, { start: 8, name: "F" }, { start: 10.9, name: "G" }, { start: 11.5, name: "G7" }, { start: 12.4, name: "Am" }, { start: 12.95, name: "Dm" }, { start: 30, name: "E" }];
  expect(chordsOver(first, 13, changes)).toEqual({ over: [["F"], [], ["G", "G7"]], after: ["Am"] });
  expect(chordsOver(second, 40, changes)).toEqual({ over: [["Dm"], []], after: ["E"] });
  expect(chordsOver(first, 13, [])).toEqual({ over: [[], [], []], after: [] });
  expect(chordsOver(first, 13, [{ start: 11, name: "C" }]).over).toEqual([["C"], [], []]);
});

test("the text comes back as it was written", () => {
  expect(textOf(lines)).toBe("Sol y mar\n離別");
  expect(lines.map(widthOf)).toEqual([9, 4]);
});

test("what the app is doing is told in words", () => {
  const working: Lyrics = { status: "working", step: "download", part: 0.345, source: null, language: null, lines: [], missing: { hear: 2.14e9, place: 0 } };
  expect(progress(working)).toContain("35 %");
  expect(progress({ ...working, step: "queue" })).toContain("descarga");
  expect(progress({ ...working, step: "queue", missing: { hear: 0, place: 0 } })).toContain("otra canción");
  expect([sizeOf(2.14e9), sizeOf(3.28e8), sizeOf(10)]).toEqual(["2.1 GB", "328 MB", "1 MB"]);
});
