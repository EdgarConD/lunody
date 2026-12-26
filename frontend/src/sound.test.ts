import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { QUALITIES } from "./music";
import { SOUNDS, type Sound } from "./sounds";

type Event = { at: number; to: number; slow?: number };
interface Note { of: "simple" | "recorded"; at: number; stop: number; volume: Event[]; rate: number; out: { on: boolean } }

/** Enough of Web Audio to know which notes were asked for and how loud each one is at any moment. */
class Output {
  currentTime = 0;
  destination = {};
  notes: Note[] = [];
  /** The volumes that go straight to the speakers: the recording, the chords of the song and the ones someone asks to hear. */
  ways: { gain: { value: number }; moves: number[]; fed: boolean }[] = [];
  resume = () => Promise.resolve();
  createGain() {
    const volume: Event[] = [];
    const node = {
      on: true, volume, moves: [] as number[], fed: false,
      gain: {
        value: 1,
        setValueAtTime: (to: number, at: number) => { volume.push({ at, to }); },
        linearRampToValueAtTime: (to: number, at: number) => { volume.push({ at, to }); },
        setTargetAtTime: (to: number, at: number, slow: number) => { volume.push({ at, to, slow }); node.on = false; node.moves.push(to); },
      },
      connect: (to: { on: boolean; fed?: boolean }) => { if (to === this.destination) this.ways.push(node); else to.fed = true; volume.length && this.notes.forEach((n) => { if (n.volume === volume) n.out = to; }); return to; },
      disconnect() {},
    };
    return node;
  }
  private source(of: Note["of"]) {
    const note: Note = { of, at: 0, stop: 0, volume: [], rate: 1, out: { on: true } };
    return {
      frequency: { value: 0 },
      playbackRate: { set value(rate: number) { note.rate = rate; } },
      connect: (to: { volume: Event[] }) => { note.volume = to.volume; this.notes.push(note); return to; },
      start: (at: number) => { note.at = at; },
      stop: (at: number) => { note.stop = at; },
    };
  }
  createOscillator() { return this.source("simple"); }
  createBufferSource() { return this.source("recorded"); }
  decodeAudioData = async () => ({ sampleRate: 1000, getChannelData: () => new Float32Array([0, 0, 1, 1]) });
}

/** How loud a note is at a moment, following what its volume was told to do. */
function loudness({ volume }: Note, moment: number) {
  let level = 0;
  volume.forEach(({ at, to, slow }, i) => {
    if (at > moment) return;
    const until = Math.min(moment, volume[i + 1]?.at ?? Infinity);
    level = slow ? to + (level - to) * Math.exp(-(until - at) / slow) : to;
  });
  return level;
}

let output: Output;
let sound: typeof import("./sound");
let online: boolean;
const C = { root: 0, quality: "maj7", bass: null };

beforeEach(async () => {
  vi.useFakeTimers();
  vi.resetModules();
  output = new Output();
  online = true;
  vi.stubGlobal("AudioContext", function () { return output; });
  vi.stubGlobal("window", globalThis);
  vi.stubGlobal("fetch", async () => ({ ok: online, statusText: "", arrayBuffer: async () => new ArrayBuffer(0) }));
  sound = await import("./sound");
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test.each(Object.keys(SOUNDS) as Sound[])("many chords in a row sound as loud as a long one: %s", async (name) => {
  await sound.setSound(name);
  sound.playChords([{ chord: C, seconds: 0.25 }, { chord: C, seconds: 4 }]);
  const [short, long] = [output.notes[0], output.notes.at(-1)!];
  for (const after of [0.01, 0.1, 0.2]) expect(loudness(short, short.at + after)).toBeCloseTo(loudness(long, long.at + after), 5);
  expect(loudness(short, 0.2)).toBeGreaterThan(0.6 * loudness(short, 0.006));
  // And it is let go when the next one comes in, without a click.
  expect(loudness(short, 0.25 + 0.5)).toBeLessThan(0.02 * loudness(short, 0.006));
  expect(loudness(short, short.stop)).toBeLessThan(0.001 * loudness(short, 0.006));
});

test("no recorded note is moved more than a semitone", async () => {
  await sound.setSound("piano");
  for (const quality of Object.keys(QUALITIES)) for (let root = 0; root < 12; root++) sound.playChord({ root, quality, bass: (root + 11) % 12 });
  expect(output.notes.length).toBeGreaterThan(500);
  for (const { rate } of output.notes) expect(Math.abs(12 * Math.log2(rate))).toBeLessThan(1.001);
});

test("another sound comes in on the chord that is playing", async () => {
  const timing = { from: 0, at: 0, speed: 1, reached: 8 };
  const stop = sound.follow({ timing }, [{ chord: C, start: 0, end: 4 }, { chord: C, start: 4, end: 8 }], 0);
  output.currentTime = 1;
  const before = [...output.notes];
  await sound.setSound("organ");
  vi.advanceTimersByTime(50);
  const added = output.notes.slice(before.length);
  expect(before.every((n) => n.of === "simple" && !n.out.on)).toBe(true);
  expect(added.map((n) => n.of)).toEqual(Array(5).fill("recorded"));
  for (const n of added) expect(n.at).toBeCloseTo(1.01, 5);
  stop();
});

test("the last sound chosen stays, and one that does not load leaves the one before", async () => {
  await Promise.all([sound.setSound("strings"), sound.setSound("simple")]);
  sound.playChord(C);
  expect(output.notes.at(-1)!.of).toBe("simple");
  online = false;
  await expect(sound.setSound("guitar")).rejects.toThrow();
  sound.playChord(C);
  expect(output.notes.at(-1)!.of).toBe("simple");
  online = true;
  await sound.setSound("guitar");
  sound.playChord(C);
  expect(output.notes.at(-1)!.of).toBe("recorded");
});

test("with the chords turned down to nothing they are silent, and one that is asked for still sounds", () => {
  sound.setChordLevel(0.1);
  sound.follow({ timing: { from: 0, at: 0, speed: 1, reached: 8 } }, [{ chord: C, start: 0, end: 4 }], 0);
  const [, chords, asked] = output.ways;
  expect([chords.fed, asked.fed]).toEqual([true, false]);
  sound.setChordLevel(0); // while one is still fading, so it must not get louder on its way out
  expect(chords.moves).toEqual([0]);
  sound.playChord(C);
  expect(asked.fed).toBe(true);
  expect(asked.moves.at(-1)).toBeGreaterThan(0.5);
});

test("the volume never jumps while something sounds", () => {
  sound.getOutput();
  const before = output.ways.map((way) => way.gain.value);
  sound.setChordLevel(0.7);
  sound.setRecordingLevel(0.2);
  expect(output.ways.map((way) => way.gain.value)).toEqual(before);
  expect(output.ways[0].moves).toEqual([0.2]);
});
