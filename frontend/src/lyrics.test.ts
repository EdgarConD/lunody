import { expect, test } from "vitest";
import { apart, chordsOver, counted, lineAt, progress, room, sizeOf, textOf, voiceAfter, wave, widthOf, wordAt, wordsUnder, type Line, type Lyrics } from "./lyrics";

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

test("a long stretch without voice is an instrumental part", () => {
  const song = [first, second, [[40, 41, "luz"]] as Line];
  expect([0, 5, 9.9].map((t) => voiceAfter(song, t, 60))).toEqual([10, 10, 10]);
  expect([10, 12.5, 13, 21, 22].map((t) => voiceAfter(song, t, 60))).toEqual([null, null, null, null, null]);
  expect([22.6, 39.9, 40, 42].map((t) => voiceAfter(song, t, 60))).toEqual([40, 40, null, null]);
  expect(voiceAfter(song, 43, 60)).toBe(Infinity);
  expect(voiceAfter(song, 43, 44)).toBeNull();
  expect(voiceAfter([[[2, 3, "ya"]]], 0, 60)).toBeNull();
});

test("the last four beats before the voice are counted", () => {
  const beats = Array.from({ length: 40 }, (_, i) => 1 + i / 2); // one each half second, from second 1
  expect([5, 7.9, 8, 8.4, 8.5, 9, 9.5, 9.9].map((t) => counted(beats, 10, t))).toEqual([-1, -1, 1, 1, 2, 3, 4, 4]);
  expect(counted(beats, 10.2, 10.1)).toBe(4); // it comes in a little after the beat
  expect(counted(beats, Infinity, 9)).toBe(-1);
  expect([0, 1, 1.5].map((t) => counted(beats, 2, t))).toEqual([-1, 3, 4]); // there were not four
});

test("the wave stays within its room, also before the first beat and after the last", () => {
  for (const t of [0, 1, 1.3, 2, 9]) for (const height of wave([1, 1.5, 2], t)) expect(height >= 0 && height <= 1).toBe(true);
  expect(wave([1, 1.5, 2], 1.2)).not.toEqual(wave([1, 1.5, 2], 1.4));
});

test("what each way of having lyrics takes is told before", () => {
  const placer = { size: 3.28e8, missing: 3.28e8 }, writer = { size: 1.81e9, missing: 1.81e9 }, there = { size: 3.28e8, missing: 0 };
  expect(room(placer, writer)).toBe("2.1 GB, se descargan una sola vez");
  expect(room(there, writer)).toBe("2.1 GB: faltan 1.8 GB por descargar");
  expect(room(there)).toBe("328 MB, ya descargados");
});

test("what the app is doing is told in words", () => {
  const working: Lyrics = { status: "working", step: "download", part: 0.345, source: null, language: null, lines: [], size: 1.8e9, models: { placer: { size: 1, missing: 0 }, writer: { size: 1, missing: 0 } } };
  expect(progress(working)).toContain("1.8 GB: 35 %");
  expect(progress({ ...working, step: "queue" })).toContain("otra canción");
  expect([sizeOf(2.14e9), sizeOf(3.28e8), sizeOf(10)]).toEqual(["2.1 GB", "328 MB", "1 MB"]);
});

test("each word goes under the bar where it is sung, with a space between two lines", () => {
  const bars = [{ first: 0, last: 4, number: 1 }, { first: 4, last: 8, number: 2 }, { first: 8, last: 12, number: 3 }];
  const beats = Array.from({ length: 12 }, (_, i) => i / 2);
  const sung: Line[] = [[[1, 1.3, "Uno "], [1.5, 1.8, "dos"]], [[1.95, 2.4, "tres "], [2.5, 3, "cuatro"]]]; // the third one comes a little before its bar
  const under = wordsUnder(bars, beats, sung);
  expect(under.map((one) => one.words.map((word) => word[2]).join(""))).toEqual(["Uno dos ", "tres cuatro ", ""]);
  expect(under.map((one) => one.from)).toEqual([0.5, 0, 0]);
});

test("words sung too fast to fit are written one after another", () => {
  const placed = apart([{ start: 0, text: "hola" }, { start: 0.1, text: "tú" }, { start: 2, text: "sí" }], 10, 1);
  expect(placed.map((one) => one.left)).toEqual([0, 4.8, 20]);
});
