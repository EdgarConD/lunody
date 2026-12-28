import { beforeEach, expect, test, vi } from "vitest";
import type { Song } from "./music";
import { forgetUnsaved, forgetWords, keepUnsaved, keepWords, keptWords, unsavedOf } from "./unsaved";

const song = { id: "a", revision: 3, title: "Una", transpose: 0, keys: [{ beat: 0, tonic: 0, mode: "major" }], beatsPerBar: 4, bars: [0], chords: [{ beat: 0, root: 0, quality: "maj", bass: null, doubtful: false }],
  jazzKept: [], jazzPicks: [], jazzEdits: [], jazzLevel: 2, video: false, duration: 1, tempo: 100, beats: [0], voiceLater: false } as Song;
const corrected = { ...song, chords: [{ ...song.chords[0], root: 5 }] };

beforeEach(() => {
  const kept = new Map<string, string>();
  vi.stubGlobal("localStorage", { getItem: (name: string) => kept.get(name) ?? null, setItem: (name: string, value: string) => kept.set(name, value), removeItem: (name: string) => kept.delete(name) });
});

test("what could not be stored is there when the song opens again, with the revision it was made on", () => {
  keepUnsaved("a", corrected, 3);
  const found = unsavedOf(song)!;
  expect(found.revision).toBe(3);
  expect(found.chart.chords[0].root).toBe(5);
  expect(found.chart).not.toHaveProperty("beats"); // only what a person can change
  expect(unsavedOf({ ...song, id: "b" })).toBeNull();
  forgetUnsaved("a");
  expect(unsavedOf(song)).toBeNull();
});

test("nobody is asked about what the program had already stored", () => {
  keepUnsaved("a", corrected, 3);
  const { doubtful, ...chord } = corrected.chords[0];
  expect(unsavedOf({ ...corrected, revision: 4, chords: [{ doubtful, ...chord }] })).toBeNull();
  expect(unsavedOf(song)).toBeNull(); // and it is not kept for later
});

test("a browser that does not lend its memory does not stop the song", () => {
  vi.stubGlobal("localStorage", { getItem: () => { throw new Error(); }, setItem: () => { throw new Error(); }, removeItem: () => { throw new Error(); } });
  keepUnsaved("a", corrected, 3);
  expect(unsavedOf(song)).toBeNull();
});

test("lyrics left half written are there until they are saved or thrown away", () => {
  keepWords("a", "la la", "la la\nlu");
  expect(keptWords("a", "la la")).toBe("la la\nlu");
  expect(keptWords("b", "la la")).toBeNull();
  forgetWords("a");
  expect(keptWords("a", "la la")).toBeNull();
  keepWords("a", "la la", "la la\nlu");
  expect(keptWords("a", "la la\nlu")).toBeNull(); // the program already has them
  expect(keptWords("a", "la la")).toBeNull();
});

test("closing the page while one correction travels and another waits is not a correction of somebody else", () => {
  const later = { ...corrected, title: "Otra" };
  keepUnsaved("a", later, 3, corrected);
  expect(unsavedOf({ ...corrected, revision: 4 })?.revision).toBe(4);
  expect(unsavedOf({ ...song, revision: 4 })?.revision).toBe(3); // what the song has now is not what was sent
  expect(unsavedOf({ ...corrected, revision: 5 })?.revision).toBe(3);
});
