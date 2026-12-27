import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import type { Player as PlayerType } from "./player";
import { Stretch, type Stereo } from "./stretch";

const RATE = 8000;
const LENGTH = 30; // seconds

/** Every sample of the recording tells its own second, so what sounds can be compared with what the player says. */
const recorded = (second: number) => Math.round((second / LENGTH) * 30000);

/** An audio clock moved by hand, which remembers what was handed over to it. */
class Clock {
  currentTime = 0;
  sampleRate = RATE;
  outputLatency = 0;
  baseLatency = 0;
  destination = {};
  pieces: { at: number; samples: Float32Array; out: { on: boolean } }[] = [];
  notes: { at: number; out: { on: boolean } }[] = [];
  resumed = 0;
  state = "running";
  close = () => { this.state = "closed"; return Promise.resolve(); };
  resume = () => { this.resumed++; return Promise.resolve(); };
  createGain() {
    const value = { value: 1, setTargetAtTime: () => { node.on = false; }, setValueAtTime() {}, linearRampToValueAtTime() {}, exponentialRampToValueAtTime() {} };
    const node = { on: true, gain: value, connect: (to: unknown) => to, disconnect() {} };
    return node;
  }
  createBuffer(_: number, length: number, rate: number) {
    const sides = [new Float32Array(length), new Float32Array(length)];
    return { length, duration: length / rate, sides, copyToChannel: (from: Float32Array, side: number) => sides[side].set(from) };
  }
  createBufferSource() {
    const piece = { at: 0, samples: new Float32Array(0) as Float32Array, out: { on: true } };
    return {
      set buffer(b: { sides: Float32Array[] }) { piece.samples = b.sides[0]; },
      connect: (out: { on: boolean }) => { piece.out = out; },
      start: (at: number) => { piece.at = at; clock.pieces.push(piece); },
    };
  }
  createOscillator() {
    const note = { at: 0, out: { on: true } };
    return { frequency: { value: 0 }, connect: () => ({ connect: (out: { on: boolean }) => { note.out = out; } }), start: (at: number) => { note.at = at; clock.notes.push(note); }, stop() {} };
  }
  /** The second of the recording that sounds now, or null in silence. */
  heard(): number | null {
    const piece = this.pieces.findLast((p) => p.out.on && p.at <= this.currentTime + 1e-9 && this.currentTime < p.at + p.samples.length / this.sampleRate);
    return piece ? (piece.samples[Math.min(piece.samples.length - 1, Math.round((this.currentTime - piece.at) * this.sampleRate))] * 32768 * LENGTH) / 30000 : null;
  }
}

let clock: Clock;
let wifi: { open: boolean; waiting: (() => void)[] };
let page: { visibilityState: string; changed: () => void };
let player: PlayerType;
let sound: typeof import("./sound");

beforeEach(async () => {
  vi.useFakeTimers();
  vi.resetModules();
  clock = new Clock();
  wifi = { open: true, waiting: [] };
  vi.stubGlobal("AudioContext", function () { return clock; });
  page = { visibilityState: "visible", changed: () => undefined };
  vi.stubGlobal("document", Object.assign(page, { addEventListener: (_: string, changed: () => void) => { page.changed = changed; }, removeEventListener() {} }));
  vi.stubGlobal("window", globalThis);
  vi.stubGlobal("fetch", async (url: string) => {
    if (!wifi.open) await new Promise<void>((go) => wifi.waiting.push(go));
    const query = new URL(url, "http://x").searchParams;
    const [start, frames] = [Number(query.get("start")), Number(query.get("frames"))];
    const samples = new Int16Array(Math.max(0, Math.min(frames, LENGTH * RATE - start)) * 2);
    for (let i = 0; i < samples.length; i++) samples[i] = recorded((start + Math.floor(i / 2)) / RATE);
    return { ok: true, arrayBuffer: async () => samples.buffer };
  });
  sound = await import("./sound");
  player = new (await import("./player")).Player("a", LENGTH);
});

afterEach(() => {
  player.close();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

/** Let time pass, and check all along that what sounds is what the player says. Slowed down, a piece can move a little to join the one before. */
async function pass(seconds: number, sounding = true, near = 0.002) {
  for (let i = 0; i < seconds * 40; i++) {
    clock.currentTime += 0.025;
    await vi.advanceTimersByTimeAsync(25);
    const heard = clock.heard();
    if (heard !== null) expect(Math.abs(heard - player.currentTime)).toBeLessThan(near);
  }
  if (sounding) expect(clock.heard()).not.toBeNull();
}

const release = () => wifi.waiting.splice(0).forEach((go) => go());
const openWifi = () => { wifi.open = true; release(); };

test("the song waits for a slow start instead of running ahead of its sound", async () => {
  wifi.open = false;
  player.close();
  player = new (await import("./player")).Player("b", LENGTH);
  const waiting = vi.fn();
  player.onWaiting = waiting;
  player.play();
  await pass(3, false);
  expect(player.currentTime).toBe(0);
  expect(waiting.mock.calls).toEqual([[true]]);
  openWifi();
  await pass(2);
  expect(player.currentTime).toBeCloseTo(1.92, 1);
  expect(waiting.mock.calls).toEqual([[true], [false]]);
});

test("a stall in the middle stops the song and its chords, and both go on together", async () => {
  const chords = Array.from({ length: LENGTH }, (_, i) => ({ chord: { root: 0, quality: "maj", bass: null }, start: i, end: i + 1 }));
  wifi.open = false;
  player.close();
  player = new (await import("./player")).Player("c", LENGTH);
  player.play();
  release(); // what was already asked for arrives, and nothing else
  const stop = sound.follow(player, chords, 0);
  await pass(12, false);
  const stuck = player.currentTime;
  expect(stuck).toBe(8); // two requests of four seconds
  expect(clock.heard()).toBeNull();
  expect(player.timing).toBeNull();
  openWifi();
  clock.notes = [];
  await pass(2.5);
  expect(player.currentTime).toBeGreaterThan(stuck + 2);
  const { from, at } = player.timing!;
  const starts = [...new Set(clock.notes.map((n) => n.at))].map((t) => from + (t - at));
  for (const start of starts.slice(1)) expect(Math.abs(start - Math.round(start))).toBeLessThan(0.001);
  expect(starts.length).toBeGreaterThan(2);
  stop();
});

test("jumps, pauses and the end of the song", async () => {
  player.play();
  await pass(1);
  player.currentTime = 12.3;
  expect(player.currentTime).toBeCloseTo(12.3, 5);
  await pass(1);
  player.pause();
  const here = player.currentTime;
  expect(here).toBeCloseTo(13.24, 1);
  await pass(1, false);
  expect(player.currentTime).toBe(here);
  player.play();
  await pass(1);
  player.currentTime = LENGTH - 1;
  await pass(1.5, false);
  expect(player.paused).toBe(true);
  expect(player.currentTime).toBe(LENGTH);
  player.play();
  await pass(0.5);
  expect(player.currentTime).toBeLessThan(1);
});

test("in another key it goes on from the same place, slowed down too, and plays nothing of the old key", async () => {
  const asked: string[] = [];
  const reply = fetch;
  vi.stubGlobal("fetch", (url: string, options: RequestInit) => { asked.push(url); return reply(url, options); });
  player.playbackRate = 0.7;
  player.play();
  await pass(3, true, 0.015);
  wifi.open = false; // the moved samples take a while
  player.semitones = 3;
  const here = player.currentTime;
  const before = asked.findIndex((url) => url.includes("semitones=3"));
  await pass(2, false, 0.015);
  expect(player.currentTime).toBe(here);
  expect(clock.heard()).toBeNull();
  openWifi();
  await pass(2, true, 0.015);
  expect(player.currentTime).toBeCloseTo(here + 1.33, 1);
  expect(asked.slice(before).every((url) => url.includes("semitones=3"))).toBe(true);
});

test("the position leaves out what a wireless speaker holds back", async () => {
  clock.outputLatency = 0.2;
  player.play();
  for (let i = 0; i < 40; i++) {
    clock.currentTime += 0.025;
    await vi.advanceTimersByTimeAsync(25);
  }
  expect(clock.heard()! - player.currentTime).toBeCloseTo(0.2, 2);
});

test.each([
  ["the speed changes", () => { player.playbackRate = 0.7; }],
  ["it jumps", () => { player.currentTime = 9; }],
])("when %s it goes on from there, also if the device stops the audio clock", async (_, change) => {
  const waiting = vi.fn();
  player.onWaiting = waiting;
  player.play();
  await pass(2);
  change();
  const here = player.currentTime;
  const asked = clock.resumed;
  await vi.advanceTimersByTimeAsync(1500); // the clock stands still
  expect(clock.resumed).toBeGreaterThan(asked);
  expect(waiting).toHaveBeenLastCalledWith(true);
  expect(player.paused).toBe(false);
  for (let i = 0; i < 40; i++) {
    clock.currentTime += 0.025;
    await vi.advanceTimersByTimeAsync(25);
  }
  expect(waiting).toHaveBeenLastCalledWith(false);
  expect(clock.heard()).not.toBeNull();
  expect(player.currentTime - here).toBeGreaterThan(0.6);
});

describe("after the device was too busy to make sound, which leaves Safari late for good", () => {
  const chords = Array.from({ length: LENGTH }, (_, i) => ({ chord: { root: 0, quality: "maj", bass: null }, start: i, end: i + 1 }));
  let clicked: boolean;
  let made: Clock[];

  beforeEach(async () => {
    clicked = false;
    made = [clock];
    vi.stubGlobal("navigator", { get userActivation() { return { isActive: clicked }; } });
    vi.stubGlobal("AudioContext", function ({ sampleRate }: { sampleRate: number }) {
      clock = Object.assign(new Clock(), { sampleRate });
      made.push(clock);
      return clock;
    });
    player.play();
    await pass(2);
    await stall();
    await pass(1);
  });

  /** The audio clock stands still and then makes up for it. */
  async function stall() {
    await vi.advanceTimersByTimeAsync(300);
    clock.currentTime += 0.3;
  }

  test("a stall while the song is paused counts too", async () => {
    clicked = true;
    player.currentTime = 1; // this makes up for the first one
    await pass(1);
    player.pause();
    await pass(1, false);
    await stall();
    await pass(1, false);
    player.play();
    expect(made.map((c) => c.state)).toEqual(["closed", "closed", "running"]);
    await pass(2);
  });

  test.each([
    ["pausing and playing", () => { player.pause(); player.play(); }],
    ["a jump", () => { player.currentTime = 1; }],
    ["another speed", () => { player.playbackRate = 0.999; }],
  ])("%s changes the output, once, and all stays together to the end", async (_, change) => {
    const stop = sound.follow(player, chords, 0);
    clicked = true;
    change();
    expect(made.map((c) => [c.sampleRate, c.state])).toEqual([[RATE, "closed"], [RATE + 1, "running"]]); // with the same rate Safari would give the late one again
    await pass(24, true, 0.015);
    const { from, at, speed } = player.timing!;
    const starts = [...new Set(clock.notes.map((n) => n.at))].map((t) => from + (t - at) * speed);
    for (const start of starts.slice(1)) expect(Math.abs(start - Math.round(start))).toBeLessThan(0.001);
    expect(starts.length).toBeGreaterThan(20);
    player.currentTime = 3;
    expect(made.length).toBe(2);
    stop();
  });

  test("it waits for a click, because without one the new output would be silent", async () => {
    player.currentTime = 1;
    await pass(1);
    expect(made.length).toBe(1);
  });

  test("it waits until the microphone, which is joined to the output, is off", async () => {
    clicked = true;
    sound.holdOutput(true);
    player.currentTime = 1;
    expect(made.length).toBe(1);
    sound.holdOutput(false);
    player.currentTime = 1;
    expect(made.length).toBe(2);
  });
});

test("when nothing stalls the output stays the same", async () => {
  const context = sound.getOutput().context;
  player.play();
  await pass(5);
  player.pause();
  await pass(5, false);
  player.play();
  await pass(2);
  player.currentTime = 1;
  expect(sound.getOutput().context).toBe(context);
  expect(clock.state).toBe("running");
});

test("it goes on after leaving the page for a while and coming back", async () => {
  player.play();
  await pass(2);
  page.visibilityState = "hidden";
  await vi.advanceTimersByTimeAsync(20_000); // an iPad stops the clock meanwhile
  expect(player.paused).toBe(false);
  const asked = clock.resumed;
  page.visibilityState = "visible";
  page.changed();
  expect(clock.resumed).toBe(asked + 1);
  await pass(1);
  expect(player.currentTime).toBeGreaterThan(2.8);
});

test("it pauses when the audio clock does not come back, and can be played again", async () => {
  const playing = vi.fn();
  player.onPlaying = playing;
  player.play();
  await pass(2);
  const here = player.currentTime;
  await vi.advanceTimersByTimeAsync(4500);
  expect(playing).toHaveBeenLastCalledWith(false);
  expect(player.currentTime).toBeCloseTo(here, 5);
  player.play();
  await pass(1);
  expect(player.currentTime).toBeGreaterThan(here + 0.8);
});

test("without the server it says so instead of waiting for ever", async () => {
  vi.stubGlobal("fetch", () => Promise.reject(new Error("offline")));
  player.close();
  player = new (await import("./player")).Player("d", LENGTH);
  const failed = vi.fn();
  player.onError = failed;
  player.play();
  await pass(5, false);
  expect(failed).toHaveBeenCalled();
  expect(player.paused).toBe(true);
});

test("what the program answers instead of the sound is told", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ detail: "El disco está lleno." }), { status: 507 }));
  player.close();
  player = new (await import("./player")).Player("e", LENGTH);
  const failed = vi.fn();
  player.onError = failed;
  player.play();
  await pass(5, false);
  expect(failed).toHaveBeenCalledWith("El disco está lleno.");
});

test.each([0.5, 0.7, 0.9])("slowed down to %s, every beat stays in its place and the pitch does not change", (speed) => {
  const rate = 44100;
  const note = 220;
  const [clicks, tone]: Float32Array[] = [new Float32Array(rate * 60), new Float32Array(rate * 60)];
  for (let i = 0; i < tone.length; i++) tone[i] = Math.sin((2 * Math.PI * note * i) / rate);
  for (let beat = 1; beat < 60; beat++) for (let i = 0; i < 200; i++) clicks[beat * rate + i] = Math.exp(-i / 40);
  const run = (samples: Float32Array) => {
    const read = (start: number, frames: number): Stereo => {
      const part = Float32Array.from({ length: frames }, (_, i) => samples[start + i] ?? 0);
      return [part, part];
    };
    const slow = new Stretch(0, speed, rate, read);
    const out: number[] = [];
    while (out.length < (samples.length / speed) * 0.98) out.push(...slow.next()![0]);
    return out;
  };
  const slowClicks = run(clicks);
  for (let beat = 1; beat < 58; beat++) {
    const middle = Math.round((beat / speed) * rate);
    const near = slowClicks.slice(middle - 4410, middle + 4410);
    const loudest = near.indexOf(Math.max(...near)) - 4410;
    expect(Math.abs(loudest) / rate).toBeLessThan(0.03);
  }
  const slowTone = run(tone).slice(rate, rate * 11);
  const turns = slowTone.filter((v, i) => i > 0 && v >= 0 && slowTone[i - 1] < 0).length;
  expect(turns / 10).toBeCloseTo(note, 0);
  expect(slowTone.reduce((most, v) => Math.max(most, Math.abs(v)), 0)).toBeLessThan(1.1);
}, 60_000);
