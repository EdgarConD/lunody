import { expect, test } from "vitest";
import codeFile from "../../chordmaker/models/swiftf0.wasm?url&inline";
import modelFile from "../../chordmaker/models/swiftf0.bin?url&inline";
import { Echo, Hearing, Level, Resampler } from "./hearing";
import { HOP, RATE } from "./pitch";

const [model, code] = [modelFile, codeFile].map((file) => Uint8Array.from(atob(file.split(",")[1]), (letter) => letter.charCodeAt(0)).buffer);

let seed = 1;
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647 - 0.5;

/** A voice that goes through notes, given for each moment, with harmonics. */
function voice(note: (time: number) => number, seconds: number, rate: number, level = 0.1) {
  let turn = 0;
  return Float32Array.from({ length: seconds * rate }, (_, i) => {
    turn += (2 * Math.PI * 440 * 2 ** ((note(i / rate) - 69) / 12)) / rate;
    return level * [1, 2, 3, 4, 5, 6].reduce((sum, h) => sum + Math.sin(turn * h + h) / h, 0);
  });
}
const listen = (sound: Float32Array, rate: number, piece = 768) => {
  const hearing = new Hearing(rate, model, code);
  const out: (number | null)[] = [];
  for (let i = 0; i < sound.length; i += piece) out.push(...hearing.take(sound.slice(i, i + piece), new Float32Array(piece)).notes);
  return out;
};
const at = (hop: number) => (hop * HOP) / RATE;

test.each([44100, 48000, 96000])("a long note is heard whole at %i Hz", (rate) => {
  const heard = listen(voice(() => 57.3, 2, rate), rate).slice(5);
  expect(heard.length).toBeGreaterThan(110);
  for (const note of heard) expect(note).toBeCloseTo(57.3, 0.7);
});

test("a run of short notes and a vibrato are followed", () => {
  const scale = [60, 62, 64, 65, 67, 65, 64, 62];
  const run = listen(voice((t) => scale[Math.floor(t / 0.12) % 8], 1.92, 48000), 48000);
  // In the middle of each note, which lasts 0.12 seconds.
  const found = scale.map((_, i) => run[Math.round(((i + 8.5) * 0.12 * RATE) / HOP)]!);
  found.forEach((note, i) => expect(Math.abs(note - scale[i])).toBeLessThan(0.5));
  const wave = (t: number) => 64 + 0.8 * Math.sin(2 * Math.PI * 5.5 * t);
  listen(voice(wave, 2, 48000), 48000).slice(6).forEach((note, i) => expect(Math.abs(note! - wave(at(i + 6)))).toBeLessThan(0.5));
});

test("a quiet microphone is enough", () => {
  const heard = listen(voice(() => 62, 2, 48000, 0.002), 48000).slice(8);
  expect(heard.filter((note) => note !== null && Math.abs(note - 62) < 0.3).length / heard.length).toBeGreaterThan(0.95);
});

test("silence and noise have no note", () => {
  const nothing = (sound: Float32Array) => listen(sound, 48000).filter((note) => note !== null).length;
  expect(nothing(new Float32Array(48000))).toBe(0);
  expect(nothing(Float32Array.from({ length: 48000 }, () => random() * 0.1))).toBeLessThan(3);
});

test("the size of the pieces does not change what is heard", () => {
  const sound = voice((t) => 55 + 6 * t, 1.5, 48000);
  const [small, large] = [listen(sound, 48000, 768), listen(sound, 48000, 6144)];
  large.slice(6).forEach((note, i) => expect(Math.abs(note! - small[i + 6]!)).toBeLessThan(0.3));
});

test("another number of samples a second keeps the sound and takes out what does not fit", () => {
  const tone = (hz: number) => new Resampler(48000, 16000).take(Float32Array.from({ length: 9600 }, (_, i) => Math.sin((2 * Math.PI * hz * i) / 48000))).slice(100, 3000);
  const size = (x: Float32Array) => Math.sqrt(x.reduce((sum, one) => sum + one * one, 0) / x.length);
  expect(size(tone(1000))).toBeCloseTo(Math.SQRT1_2, 2);
  expect(size(tone(11000))).toBeLessThan(0.01);
});

test("the level goes up for a quiet voice, and does not fall in a breath", () => {
  const level = new Level();
  const loud = (amount: number, hops: number) => { for (let i = 0; i < hops; i++) level.even(new Float32Array(HOP).fill(amount)); return level.loud; };
  loud(0.01, 1500);
  expect(level.even(new Float32Array(HOP).fill(0.01))[0]).toBeGreaterThan(0.05);
  const singing = loud(0.2, 100);
  expect(loud(0, 60)).toBeGreaterThan(singing * 0.9);
});

test("the song is noticed when it comes in through the microphone, and a voice alone is not", () => {
  const seconds = 6;
  const song = Float32Array.from({ length: seconds * 4000 }, () => random() * 0.4);
  const sung = voice((t) => 57 + 5 * Math.sin(t), seconds, 4000, 0.05);
  const check = (mine: Float32Array) => {
    const echo = new Echo();
    let times = 0;
    for (let i = 0; i < mine.length; i += 64) if (echo.heard(mine.slice(i, i + 64), song.slice(i, i + 64), 0.05) !== null) times++;
    return times;
  };
  expect(check(sung)).toBe(0);
  expect(check(sung.map((x, i) => x + 0.1 * (song[i - 560] ?? 0)))).toBeGreaterThan(2);
});

test("with the song coming in through speakers, only who sings is heard", () => {
  const seconds = 14;
  const tune = [60, 64, 67, 65];
  // Real music has more than notes: drums, consonants and air, which is what gives the delay away.
  const song = voice((t) => tune[Math.floor(t) % 4], seconds, 48000, 0.1).map((x) => x + random() * 0.1);
  const sung = voice(() => 57, seconds, 48000, 0.1);
  // The person sings from second 7 to 11.
  const mine = song.map((_, i) => 0.1 * (song[i - 6720] ?? 0) + (i >= 7 * 48000 && i < 11 * 48000 ? sung[i] : 0) + random() * 0.0004);
  const hearing = new Hearing(48000, model, code);
  const notes: (number | null)[] = [];
  let echo = false;
  for (let i = 0; i < mine.length; i += 768) {
    const told = hearing.take(mine.slice(i, i + 768), song.slice(i, i + 768));
    notes.push(...told.notes);
    echo ||= told.echo;
  }
  const share = (from: number, to: number) => {
    const part = notes.slice((from * RATE) / HOP, (to * RATE) / HOP);
    return part.filter((note) => note !== null && Math.abs(note - 57) < 0.5).length / part.length;
  };
  const silent = notes.slice((4 * RATE) / HOP, (6.8 * RATE) / HOP);
  expect(echo).toBe(true);
  expect(share(7.1, 10.9)).toBeGreaterThan(0.9);
  expect(silent.filter((note) => note !== null).length / silent.length).toBeLessThan(0.1);
});
