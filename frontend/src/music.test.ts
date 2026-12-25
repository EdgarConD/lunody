import { expect, test } from "vitest";
import { barsFrom, barsOf, chordName, keyAt, lastAtOrBefore, noteNames, parseChord, putChord, putKey, QUALITIES, QUALITY_ORDER, replaceAll, type Chord } from "./music";

const chord = (beat: number, root: number, quality = "maj", bass: number | null = null): Chord => ({ beat, root, quality, bass, doubtful: true });
const flats = noteNames({ tonic: 1, mode: "major" });

test("every chord survives being written and read back", () => {
  for (const quality of Object.keys(QUALITIES)) {
    for (let root = 0; root < 12; root++) {
      const written = chordName(chord(0, root, quality, (root + 4) % 12), flats);
      expect(parseChord(written), written).toEqual({ root, quality, bass: (root + 4) % 12 });
    }
  }
});

test("the menu offers every chord type once", () => {
  expect([...QUALITY_ORDER].sort()).toEqual(Object.keys(QUALITIES).sort());
});

test("reads the usual alternative spellings", () => {
  expect(parseChord("Bb-7")).toEqual({ root: 10, quality: "min7", bass: null });
  expect(parseChord("F♯ø")).toEqual({ root: 6, quality: "hdim7", bass: null });
  expect(parseChord("CM7/C")).toEqual({ root: 0, quality: "maj7", bass: null });
  expect(parseChord("Cm7")).not.toEqual(parseChord("CM7"));
  expect(parseChord("N.C.")).toEqual({ root: null, quality: "N", bass: null });
  for (const wrong of ["", "H7", "Cfoo", "C/", "/E"]) expect(parseChord(wrong), wrong).toBeNull();
});

test("names follow the key", () => {
  expect(noteNames({ tonic: 3, mode: "minor" })[6]).toBe("Gb");
  expect(noteNames({ tonic: 4, mode: "major" })[6]).toBe("F#");
});

test("a key change rules from its beat on and can be taken back", () => {
  const start = [{ beat: 0, tonic: 1, mode: "major" as const }];
  const changed = putKey(start, 8, { tonic: 2, mode: "major" });
  const name = (beat: number) => chordName(chord(beat, 2, "maj", 6), noteNames(keyAt(changed, beat)));
  expect([name(7), name(8), name(20)]).toEqual(["D/Gb", "D/F#", "D/F#"]);
  expect(putKey(changed, 8, null)).toEqual(start);
});

test("putting a chord replaces the one on that beat and keeps the order", () => {
  const out = putChord([chord(0, 0), chord(4, 5)], chord(4, 7));
  expect(out.map((c) => [c.beat, c.root])).toEqual([[0, 0], [4, 7]]);
  expect(putChord(out, chord(2, 9)).map((c) => c.beat)).toEqual([0, 2, 4]);
});

test("replacing all only touches equal chords", () => {
  const out = replaceAll([chord(0, 0), chord(4, 0, "7"), chord(8, 0)], chord(0, 0), { root: 0, quality: "maj7", bass: null });
  expect(out.map((c) => c.quality)).toEqual(["maj7", "7", "maj7"]);
});

test("bars: pickup beats are bar zero, and moving a bar line leaves earlier bars alone", () => {
  const beats = Array.from({ length: 10 }, (_, i) => i);
  expect(barsOf({ bars: [2, 6], beats, beatsPerBar: 4 })).toEqual([
    { first: 0, last: 2, number: 0 }, { first: 2, last: 6, number: 1 }, { first: 6, last: 10, number: 2 },
  ]);
  expect(barsFrom([0, 4, 8], 5, 3, 12)).toEqual([0, 4, 5, 8, 11]);
});

test("finds the beat that is sounding", () => {
  const beats = [0.5, 1, 1.5];
  expect([0, 0.5, 1.2, 9].map((t) => lastAtOrBefore(beats, t, (b) => b))).toEqual([0, 0, 1, 2]);
});
