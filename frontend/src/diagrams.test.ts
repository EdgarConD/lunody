import { expect, test } from "vitest";
import { guitarShape, hold, pitches } from "./guitar";
import { parseChord, QUALITIES, type Named } from "./music";
import { KEYS, pianoHands } from "./piano";

const every: Named[] = Object.keys(QUALITIES).flatMap((quality) =>
  Array.from({ length: 144 }, (_, i) => ({ root: i % 12, quality, bass: i % 12 === Math.floor(i / 12) ? null : Math.floor(i / 12) })));
const notesOf = ({ root, quality }: Named) => QUALITIES[quality][1].map((step) => (root! + step) % 12);
/** What a chord can go without: its fifth, if it is a plain one and there are other notes to tell it by. */
const spare = ({ root, quality }: Named) => (notesOf({ root, quality, bass: null }).length > 3 && QUALITIES[quality][1].includes(7) ? (root! + 7) % 12 : null);
const written = (name: string) => guitarShape(parseChord(name)!)!.frets.map((fret) => fret ?? "x").join("");
const fingering = (name: string) => guitarShape(parseChord(name)!)!.fingers.map((finger) => finger ?? "-").join("");

test("the piano plays every chord over its bass, with all that gives it its name", () => {
  for (const chord of every) {
    const { bass, chord: right } = pianoHands(chord)!;
    const name = JSON.stringify(chord);
    expect(bass, name).toBe(chord.bass ?? chord.root);
    expect(right.every((key) => key > bass && key < KEYS), name).toBe(true);
    expect(right[right.length - 1] - right[0], name).toBeLessThanOrEqual(14);
    const heard = new Set([bass, ...right].map((key) => key % 12));
    const missing = notesOf(chord).filter((note) => !heard.has(note));
    expect(missing.every((note) => note === spare(chord)), name).toBe(true);
    expect([...heard].every((note) => note === bass || notesOf(chord).includes(note)), name).toBe(true);
  }
});

test("the right hand stays in one place and avoids notes that rub", () => {
  const hands = (name: string) => Object.values(pianoHands(parseChord(name)!)!).flat();
  expect(hands("C")).toEqual([0, 16, 19, 24]);
  expect(hands("C/E")).toEqual([4, 16, 19, 24]);
  expect(hands("Dbmaj7")).toEqual([1, 17, 20, 24]); // no C beside a Db
  expect(hands("Ab/Gb")).toEqual([6, 15, 20, 24]);
  expect(hands("C7#9")).toEqual([0, 16, 19, 22, 27]);
  expect(hands("G13")).toEqual([7, 17, 23, 26, 28]);
});

test("the guitar plays every chord with its bass below, and a hand can hold it", () => {
  for (const chord of every) {
    const name = JSON.stringify(chord);
    const shape = guitarShape(chord)!;
    expect(shape, name).not.toBeNull();
    const heard = pitches(shape.frets).filter((pitch) => pitch !== null);
    const low = chord.bass ?? chord.root!;
    expect(Math.min(...heard) % 12, name).toBe(low);
    const missing = notesOf(chord).filter((note) => !heard.some((pitch) => pitch % 12 === note));
    const rare = notesOf(chord).length > 4 && chord.bass !== null; // too many notes for four fingers: the root can go too
    expect(missing.every((note) => note === spare(chord) || (rare && note === chord.root)), name).toBe(true);
    expect(heard.slice(1).every((pitch) => notesOf(chord).includes(pitch % 12)), name).toBe(true);
    const pressed = shape.frets.filter((fret) => fret);
    expect(Math.max(...pressed as number[]) - Math.min(...pressed as number[]), name).toBeLessThanOrEqual(3);
    shape.frets.forEach((fret, i) => expect(shape.fingers[i] !== null, name).toBe(Boolean(fret)));
    // Only the finger that lies across the strings can press more than one.
    for (const finger of [1, 2, 3, 4]) if (finger > 1 || !shape.barre) expect(shape.fingers.filter((f) => f === finger).length, name).toBeLessThanOrEqual(1);
  }
}, 20_000);

test("the usual shapes come out as everybody plays them", () => {
  const usual = `C x32010, D xx0232, E 022100, F 133211, G 320003, A x02220, B x24442, Bb x13331, Eb x68886, Ab 466544, Db x46664, Gb 244322,
    Am x02210, Bm x24432, Cm x35543, Dm xx0231, Em 022000, Fm 133111, Gm 355333, F#m 244222, C#m x46654, Bbm x13321, C7 x32310, D7 xx0212, E7 020100,
    G7 320001, A7 x02020, B7 x21202, F7 131211, Bb7 x13131, Cmaj7 x32000, Dmaj7 xx0222, Emaj7 021100, Gmaj7 320002, Amaj7 x02120, Am7 x02010, Dm7 xx0211,
    Em7 020000, Bm7 x24232, Cm7 x35343, Gm7 353333, Asus4 x02230, Dsus4 xx0233, Asus2 x02200, Dsus2 xx0230, G/B x20003, D/F# 200232, C/G 332010, C/E 032010`;
  const found = usual.split(",").map((entry) => entry.trim().split(" ")).map(([name, frets]) => [name, frets, written(name)]);
  expect(found.filter(([, frets, mine]) => frets !== mine)).toEqual([]);
});

test("each finger goes to its own fret, and the index lies down when it has to", () => {
  expect(["C", "D", "E", "G", "F", "Bm", "Bb7", "Dm7", "F7/A"].map(fingering)).toEqual(["-32-1-", "---132", "-231--", "21---3", "134211", "-13421", "-13141", "---211", "--1211"]);
  expect(guitarShape(parseChord("F")!)!.barre).toEqual({ fret: 1, from: 0, to: 5 });
  expect(guitarShape(parseChord("A")!)!.barre).toBeNull();
  expect(hold([1, 2, 3, 4, 4, 1])).toBeNull(); // an index and four more
});

test("no chord, no drawing", () => {
  const silence = { root: null, quality: "N", bass: null };
  expect([pianoHands(silence), guitarShape(silence)]).toEqual([null, null]);
});
