import { expect, test } from "vitest";
import { barsFrom, barsOf, chordName, editsFor, jazzChords, keyAt, keyName, lastAtOrBefore, moveChords, moveEdits, moveKeys, movePlan, noteNames, noteNear, shotsOf, otherNames, parseBeat, parseChord, placesIn, putChord, putKey, QUALITIES, QUALITY_ORDER, replaceAll, rulerOf, secondsAt, starred, sungName, shortlist, type Change, type Chord, type Choice, type Plan, type Shot } from "./music";
import { upperNotes } from "./sound";

const chord = (beat: number, root: number, quality = "maj", bass: number | null = null): Chord => ({ beat, root, quality, bass, doubtful: true });

test("every chord survives being written and read back", () => {
  for (const mode of ["major", "minor"] as const) {
    for (let i = 0; i < 12 ** 3; i++) {
      const [root, bass, tonic] = [i % 12, Math.floor(i / 12) % 12, Math.floor(i / 144)];
      for (const quality of Object.keys(QUALITIES)) {
        const written = chordName(chord(0, root, quality, bass), { tonic, mode });
        expect(parseChord(written), written).toEqual({ root, quality, bass: bass === root ? null : bass });
      }
    }
  }
});

test("the menu offers every chord type once", () => {
  expect([...QUALITY_ORDER].sort()).toEqual(Object.keys(QUALITIES).sort());
});

test("a song in another key is written as in sheet music, also after its own key changes", () => {
  const keys = [{ beat: 0, tonic: 6, mode: "major" as const }, { beat: 4, tonic: 7, mode: "major" as const }]; // Gb, then G
  const chords = [chord(0, 6, "maj", 10), chord(1, 8, "min7"), chord(2, 1, "7"), chord(3, 2, "7#9"), chord(4, 7), chord(5, 11, "min9b5"), chord(6, 4, "7#5b9"), chord(7, 9, "7", 7)];
  const written = (by: number) => [...moveKeys(keys, by).map(keyName), ...moveChords(chords, by).map((c) => chordName(c, keyAt(moveKeys(keys, by), c.beat)))].join(" ");
  expect(written(0)).toBe("Gb mayor G mayor Gb/Bb Abm7 Db7 D7#9 G Bm9b5 E7#5b9 A7/G");
  expect(written(1)).toBe("G mayor Ab mayor G/B Am7 D7 Eb7#9 Ab Cm9b5 F7#5b9 Bb7/Ab");
  expect(written(-2)).toBe("E mayor F mayor E/G# F#m7 B7 C7#9 F Am9b5 D7#5b9 G7/F");
  expect(written(4)).toBe("Bb mayor B mayor Bb/D Cm7 F7 Gb7#9 B D#m9b5 G#7#5b9 C#7/B");
});

test("moving a song and moving it back changes nothing", () => {
  const chords = [chord(0, 11, "maj9", 3), { ...chord(1, 0), root: null, quality: "N" }];
  for (let by = -11; by <= 11; by++) expect(moveChords(moveChords(chords, by), -by)).toEqual(chords);
  expect(moveChords(chords, 0)).toBe(chords); // so what depends on it is not worked out again
});

test("the jazz version sounds in the new key at once, before its explanations are written again", () => {
  const plan: Plan = { transpose: 1, answers: [], base: [chord(0, 0)], changes: [{ beat: 0, end: 4, kind: "seventh", options: [{ id: "maj7", level: 1, end: 4, chords: [chord(0, 0, "maj7", 4)], why: "", effect: "", limits: null }] }] };
  expect(jazzChords(movePlan(plan, -3), [], [])).toEqual([chord(0, 9, "maj7", 1)]);
  expect(jazzChords(movePlan(plan, -3), [0], [])).toEqual([chord(0, 9)]);
  expect(movePlan(plan, -3).transpose).toBe(-2);
});

test("reads the usual alternative spellings", () => {
  expect(parseChord("Bb-7")).toEqual({ root: 10, quality: "min7", bass: null });
  expect(parseChord("F♯ø")).toEqual({ root: 6, quality: "hdim7", bass: null });
  expect(parseChord("E7b9#5")).toEqual({ root: 4, quality: "7#5b9", bass: null });
  expect(parseChord("CM7/C")).toEqual({ root: 0, quality: "maj7", bass: null });
  expect(parseChord("Cm7")).not.toEqual(parseChord("CM7"));
  expect(parseChord("N.C.")).toEqual({ root: null, quality: "N", bass: null });
  for (const wrong of ["", "H7", "Cfoo", "C/", "/E"]) expect(parseChord(wrong), wrong).toBeNull();
});

test("reads two chords that share a beat, and one written with a space", () => {
  expect(parseBeat("Bb/D Eb")).toEqual([parseChord("Bb/D"), parseChord("Eb")]);
  expect(parseBeat("[Bb/D  Eb]")).toEqual(parseBeat("Bb/D Eb"));
  expect(parseBeat("Bb m7")).toEqual([parseChord("Bbm7")]);
  for (const wrong of ["", "Bb/D Eb F", "Bb H7", "[]"]) expect(parseBeat(wrong), wrong).toBeNull();
});

test("half a beat falls between its beats", () => {
  expect([0, 0.5, 1, 1.5].map((b) => secondsAt([1, 2], b, 4))).toEqual([1, 1.5, 2, 3]);
  expect(placesIn(4, 7, (half) => half === 5.5)).toEqual([4, 5, 5.5, 6]);
});

test("offers the other names of a chord over the same bass", () => {
  const others = (text: string) => otherNames(parseChord(text)!).map((c) => chordName(c, { tonic: 1, mode: "major" }));
  expect(others("Absus4").slice(0, 2)).toEqual(["Gb/Ab", "Ebm7/Ab"]);
  expect(others("Gb/Ab").slice(0, 2)).toEqual(["Absus4", "Ebm7/Ab"]);
  expect(others("Ebm7/Ab").slice(0, 2)).toEqual(["Absus4", "Gb/Ab"]);
  expect(others("Ab7/Gb")).toContain("Ab/Gb");
  expect(others("Ab6")).toEqual(["Fm7/Ab"]);
  expect(others("Bdim7")).toHaveLength(3);
  for (const plain of ["Db", "Ebm", "Ab7", "Db/F", "N.C."]) expect(others(plain), plain).toEqual([]);
});

test("the options start with the written chord and repeat nothing", () => {
  const read = (text: string) => parseChord(text)!;
  const found = ["C", "C/E", "Am7/C", "C/F", "F", "G", "Am", "Em", "Dm", "Bb"].map(read);
  const names = shortlist(read("C6"), found).map((c) => chordName(c, { tonic: 0, mode: "major" }));
  expect(names).toEqual(["C6", "C", "C/E", "C/F", "F", "G", "Am"]);
});

test("names follow the key", () => {
  expect(noteNames({ tonic: 3, mode: "minor" })[6]).toBe("Gb");
  expect(noteNames({ tonic: 4, mode: "major" })[6]).toBe("F#");
});

// tests/test_app.py checks the same table for the PDF and the text.
test.each([
  [2, "major", 10, "maj7", null, "Bbmaj7"],
  [2, "major", 6, "7", 10, "F#7/A#"],
  [2, "minor", 1, "dim7", null, "C#dim7"],
  [2, "minor", 9, "7", 1, "A7/C#"],
  [3, "major", 2, "7", 6, "D7/F#"],
  [0, "major", 6, "hdim7", null, "F#m7b5"],
  [0, "major", 1, "maj7", null, "Dbmaj7"],
  [0, "major", 3, "dim7", null, "Ebdim7"],
  [6, "major", 11, "maj", 1, "B/Db"],
  [1, "major", 5, "7", 9, "F7/A"],
  [6, "major", 8, "min9b5", 2, "Abm9b5/D"],
  [7, "major", 0, "maj7b5", 6, "Cmaj7b5/F#"],
  [7, "major", 4, "7#5b9", null, "E7#5b9"],
  [7, "major", 2, "7#11", 8, "D7#11/G#"],
] as const)("in key %i %s, chord %i %s over %s is %s", (tonic, mode, root, quality, bass, name) => {
  expect(chordName({ root, quality, bass }, { tonic, mode })).toBe(name);
});

test("a key change rules from its beat on and can be taken back", () => {
  const start = [{ beat: 0, tonic: 1, mode: "major" as const }];
  const changed = putKey(start, 8, { tonic: 2, mode: "major" });
  const name = (beat: number) => chordName(chord(beat, 6, "min", 9), keyAt(changed, beat));
  expect([name(7), name(8), name(20)]).toEqual(["Gbm/A", "F#m/A", "F#m/A"]);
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

const place = (beat: number, end: number, ...options: Chord[]): Change => ({
  beat, end, kind: "seventh", options: options.map((c) => ({ id: c.quality, level: 1, end, why: "", effect: "", limits: null, chords: [c] })),
});
const plan: Plan = {
  transpose: 0, answers: [], base: [chord(0, 0), chord(4, 5)],
  changes: [place(0, 4, chord(0, 0, "maj7"), chord(0, 0, "maj6")), place(2, 4, chord(2, 0, "7"))],
};
const jazz = (kept: number[], picks: Choice[] = []) => jazzChords(plan, kept, picks).map((c) => [c.beat, c.quality]);

test("a jazz change left out gives back the original chord", () => {
  expect(jazz([])).toEqual([[0, "maj7"], [2, "7"], [4, "maj"]]);
  expect(jazz([0])).toEqual([[0, "maj"], [2, "7"], [4, "maj"]]);
  expect(jazz([0, 2])).toEqual([[0, "maj"], [4, "maj"]]);
});

test("another option can be picked, and one that is not there falls back to the recommended one", () => {
  expect(jazz([], [{ beat: 0, option: "maj6" }])).toEqual([[0, "maj6"], [2, "7"], [4, "maj"]]);
  expect(jazz([], [{ beat: 0, option: "colour" }, { beat: 3, option: "7" }])).toEqual(jazz([]));
  expect(jazz([0], [{ beat: 0, option: "maj6" }])).toEqual(jazz([0]));
});

test("an optional place keeps the chord until one of its ideas is picked", () => {
  const ideas: Plan = { ...plan, changes: [plan.changes[0], { ...place(2, 4, chord(2, 9, "7")), optional: true }] };
  const names = (kept: number[], picks: Choice[]) => jazzChords(ideas, kept, picks).map((c) => c.quality);
  expect(names([], [])).toEqual(["maj7", "maj"]);
  expect(names([], [{ beat: 2, option: "7" }])).toEqual(["maj7", "7", "maj"]);
  expect(names([2], [{ beat: 2, option: "7" }])).toEqual(["maj7", "maj"]);
});

test("what a person writes in the jazz version stays over the proposals and moves with the song", () => {
  const proposed = jazzChords(plan, [], []);
  const first = proposed[0];
  const mine = editsFor([], proposed, proposed, putChord(proposed, chord(first.beat, 2, "min9")));
  expect(mine).toEqual([{ beat: first.beat, chord: { root: 2, quality: "min9", bass: null } }]);
  const shown = jazzChords(plan, [], [], mine);
  expect(shown[0]).toMatchObject({ beat: first.beat, root: 2, quality: "min9" });
  expect(shown.slice(1)).toEqual(proposed.slice(1));
  expect(moveEdits(moveEdits(mine, 3), -3)).toEqual(mine);
  // Going back to what was proposed leaves nothing written.
  expect(editsFor(mine, proposed, shown, proposed)).toEqual([]);
});

test("a chord taken out of the jazz version stays out", () => {
  const proposed = jazzChords(plan, [], []);
  const last = proposed[proposed.length - 1];
  const without = editsFor([], proposed, proposed, proposed.filter((c) => c !== last));
  expect(without).toEqual([{ beat: last.beat, chord: null }]);
  expect(jazzChords(plan, [], [], without)).toEqual(proposed.slice(0, -1));
});

test("a ninth never sticks out above the other chords", () => {
  expect(upperNotes(6, "maj9")).toEqual([54, 58, 61, 65, 68]);
  expect(upperNotes(8, "9").sort()).toEqual([58, 60, 63, 66]); // Ab9 over its bass
  for (let root = 0; root < 12; root++) for (const quality of ["9", "min9", "maj9", "maj9#5"]) expect(Math.max(...upperNotes(root, quality))).toBeLessThan(71);
});

test("a sung note is named with its octave and spelled as in its chord", () => {
  const minor = { tonic: 2, mode: "minor" as const };
  expect([69, 60, 81, 73].map((n) => sungName(n, undefined, minor))).toEqual(["A4", "C4", "A5", "Db5"]);
  expect(sungName(73, chord(0, 9, "7"), minor)).toBe("C#5");
});

test("a touch finds the note under it, or a narrow one beside it", () => {
  const notes = [{ start: 1, end: 1.5, note: 60 }, { start: 1.5, end: 1.6, note: 62 }, { start: 3, end: 4, note: 64 }];
  const found = [1.2, 1.55, 1.68, 2.92, 2.2, 0.5, 9].map((t) => noteNear(notes, t, 0.12)?.note);
  expect(found).toEqual([60, 62, 62, 64, undefined, undefined, undefined]);
  expect(noteNear([], 1, 1)).toBeUndefined();
});

const sung = (...pitches: number[]) => pitches.map((note, i) => ({ start: i, end: i + 0.9, note }));
const shotAt = (shots: Shot[], time: number) => shots[lastAtOrBefore(shots, time, (s) => s.time)];

test("the strip of the voice follows a leap, and stays still while the notes fit", () => {
  const strip = { span: 14, widest: 14, ahead: 3, behind: 0 };
  expect(shotsOf(sung(60, 64, 67, 62, 60), strip)).toHaveLength(1);
  const notes = sung(58, 60, 58, 77, 77, 60, 58, 41);
  for (const { start, note } of notes) {
    const { floor } = shotAt(shotsOf(notes, strip), start);
    expect(note >= floor && note <= floor + 14, `${note} from ${floor}`).toBe(true);
  }
  expect(shotsOf([], strip)).toEqual([]);
});

test("the view goes back before a big leap comes in, and closer when it has gone", () => {
  // From G#4 down to D#3, and then some quiet notes.
  const notes = sung(66, 68, 66, 64, 61, 59, 58, 59, 61, 51, 51, 54, 58, 59, 58, 59, 58, 59, 58, 59, 58, 59, 58, 59, 58, 59);
  const shots = shotsOf(notes, { span: 16, widest: 28, ahead: 6, behind: 2 });
  expect(shotAt(shots, 0).span).toBe(16);
  for (let time = 0; time < notes.length; time += 0.25) {
    const { floor, span } = shotAt(shots, time);
    for (const n of notes.filter((n) => n.end > time - 2 && n.start <= time + 6)) expect(n.note > floor && n.note < floor + span, `${n.note} at ${time}`).toBe(true);
  }
  expect(shotAt(shots, 3).span).toBe(20);
  expect(shotAt(shots, 20).span).toBe(16);
  expect(shots.length).toBeLessThan(6);
});

test("the view never goes further back than its limit, and keeps what sounds", () => {
  const notes = sung(40, 80, 40, 80);
  const shots = shotsOf(notes, { span: 16, widest: 28, ahead: 6, behind: 2 });
  for (const { start, note } of notes) {
    const { floor, span } = shotAt(shots, start);
    expect(span <= 28 && note >= floor && note <= floor + span).toBe(true);
  }
});

test("the lines behind the voice are the first and the fifth note of the key", () => {
  const lines = rulerOf({ tonic: 10, mode: "major" }); // Bb
  expect(lines.filter(({ note }) => note >= 58 && note < 72)).toEqual([{ note: 58, name: "Bb3" }, { note: 65, name: "F4" }, { note: 70, name: "Bb4" }]);
});

test("at most one idea in each four bars carries a star, and using it takes the star away", () => {
  const option = (id: string, clash = false) => ({ id, level: 1 as const, end: 0, chords: [chord(0, 0)], why: "", effect: "", limits: null, ...(clash && { clash: { text: "", beats: [] } }) });
  const idea = (beat: number, options: string[], more: Partial<Change> = {}): Change => ({ beat, end: beat + 2, kind: "passing", optional: true, options: options.map((id) => option(id)), ...more });
  const bars = barsOf({ bars: [0, 4, 8, 12, 16, 20, 24, 28], beats: Array.from({ length: 32 }, (_, i) => i), beatsPerBar: 4 } as never);
  const song: Plan = { transpose: 0, answers: [], base: [chord(0, 0)], changes: [
    idea(2, ["a"]), idea(6, ["a", "b"]), idea(8, ["a", "b", "c"], { kind: "seventh" }),
    idea(12, ["a"], { optional: undefined }), idea(14, ["a", "b", "c"]), // its bar already changes
    idea(18, [], { options: [option("a", true)] }), idea(22, ["a"]),
  ] };
  expect(starred(song, bars, [], [])).toEqual([6, 22]);
  expect(starred(song, bars, [{ beat: 6, option: "b" }], [])).toEqual([22]);
  expect(starred(song, bars, [], [{ beat: 23, chord: chord(23, 0) }])).toEqual([6]);
});

test("going back to the first chord in all the places leaves each one on its beat", () => {
  const chords: Chord[] = [0, 4, 8].map((beat) => ({ beat, root: 7, quality: "7", bass: null, doubtful: false }));
  const first = chords[1]; // the panel offers the chord it found, which knows its own beat
  const changed = replaceAll(chords, first, { root: null, quality: "N", bass: null });
  expect(replaceAll(changed, changed[1], first)).toEqual(chords);
});
