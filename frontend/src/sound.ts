import { QUALITIES, type Chord } from "./music";
import type { Player } from "./player";
import { load, type Sampled, type Sound } from "./sounds";

type Named = Pick<Chord, "root" | "quality" | "bass">;

interface Output { context: AudioContext; /** Samples of the recording in each of its seconds. The context can go a little faster. */ rate: number; recording: GainNode; chords: GainNode; /** The chords someone asks to hear, apart from the ones that go with the song. */ asked: GainNode }

let ready: Output | undefined;
let output: GainNode | undefined;
const LOUDEST = 1.6;
let firstRate = 0;
let chordLevel = 0;
let recordingLevel = 1;
let wanted: Sound = "simple";
/** The recorded sound that plays the chords, or null for the simple one, which needs nothing loaded. */
let sampled: Sampled | null = null;

const STALL = 0.05; // seconds the audio clock can fall behind the one of the page before it counts as a stall; it always moves in small steps
const DEAF = 0.15; // seconds without a look, because the page itself was stuck
const LOOK = 100; // milliseconds between looks, also while the song is paused; the player looks more often
const DRIFT = 0.001; // two clocks never go at exactly the same pace
let watched: { looked: number; least: number } | null = null;
let late = false;
let held = false;
let renewed = 0;
let looking = 0;

/** The recording and the chords go through the same output, each with its own volume. */
export function getOutput(): Output {
  if (!ready) {
    const context = new AudioContext(renewed ? { sampleRate: firstRate + renewed } : undefined);
    firstRate ||= context.sampleRate;
    const recording = context.createGain();
    const chords = context.createGain();
    const asked = context.createGain();
    for (const one of [recording, chords, asked]) one.connect(context.destination);
    recording.gain.value = recordingLevel;
    chords.gain.value = chordLevel * LOUDEST;
    asked.gain.value = askedLevel() * LOUDEST;
    looking ||= window.setInterval(watchOutput, LOOK);
    ready = { context, rate: firstRate, recording, chords, asked };
    // Otherwise the silent mode of an iPad silences everything.
    const session = (navigator as { audioSession?: { type: string } }).audioSession;
    if (session) session.type = "playback";
  }
  return ready;
}

/**
 * Look, many times a second, whether the audio clock stalls. When the device is too busy to make sound in time, Safari plays the silence
 * and then everything after it, late by as much as the stall lasted and for good, and nothing it tells the page shows it.
 */
export function watchOutput() {
  const { context } = getOutput();
  const now = performance.now() / 1000;
  if (watched && now - watched.looked > DEAF) late = true;
  if (context.state !== "running" || !context.currentTime) {
    watched = null;
    return;
  }
  const behind = now - context.currentTime;
  if (watched) {
    if (behind > watched.least + STALL) late = true;
    watched.least = Math.min(behind, watched.least + (now - watched.looked) * DRIFT);
    watched.looked = now;
  } else watched = { looked: now, least: behind };
}

/**
 * After a stall, change the output for another one, which is on time. Call it before something new sounds: what the old one was playing is cut.
 * It has to come from a click, or the new one would stay silent.
 */
export function catchUp() {
  if (!late || held || !ready || !(navigator.userActivation?.isActive ?? true)) return;
  ready.context.close().catch(() => undefined);
  // Safari gives an output with the same rate the late one again. One more sample each second is not heard, and the player counts it.
  renewed++;
  ready = output = undefined;
  watched = null;
  late = false;
}

/** While the microphone listens it is joined to this output, which cannot change then. */
export function holdOutput(on: boolean) { held = on; }

/** Let the output sound. It has to come from a click. */
export function wake() {
  getOutput().context.resume().catch(() => undefined); // the player notices when it does not sound
}

/** With the chords turned off, one that someone asks to hear still sounds. */
const askedLevel = () => chordLevel || 0.6;

/** Without a jump, which would be heard as a click while the sound goes on. */
const turn = ({ gain }: GainNode, level: number) => { gain.setTargetAtTime(level, getOutput().context.currentTime, 0.015); };

/** Set how loud the chords sound, from 0 to 1. */
export function setChordLevel(level: number) {
  chordLevel = level;
  if (!ready) return;
  turn(ready.chords, level * LOUDEST);
  turn(ready.asked, askedLevel() * LOUDEST);
}

/** Set how loud the recording sounds, from 0 to 1. */
export function setRecordingLevel(level: number) {
  recordingLevel = level;
  if (ready) turn(ready.recording, level);
}

/** Choose what plays the chords. Until it has loaded they keep the sound they had. Fails if it cannot be loaded. */
export async function setSound(sound: Sound) {
  wanted = sound;
  const loaded = sound === "simple" ? null : await load(getOutput().context, sound);
  if (wanted === sound) sampled = loaded; // unless another one was chosen meanwhile
}

/** Fade out whatever chord still sounds. */
export function silence() {
  if (!output) return;
  const old = output;
  old.gain.setTargetAtTime(0, getOutput().context.currentTime, 0.03);
  setTimeout(() => old.disconnect(), 300);
  output = undefined;
}

/** Play a chord softly, bass note first, to compare it with the recording. */
export function playChord(chord: Named, seconds = 1.8) {
  playChords([{ chord, seconds }]);
}

export function playChords(list: { chord: Named; seconds: number }[]) {
  wake();
  const play = newPlayer("asked");
  let at = getOutput().context.currentTime;
  for (const { chord, seconds } of list) {
    play(chord, at, seconds);
    at += seconds;
  }
}

/** Silence the previous chords and return a function that plays one at a second of the audio clock. */
function newPlayer(through: "chords" | "asked") {
  const { context, [through]: way } = getOutput();
  silence();
  const target = context.createGain();
  target.connect(way);
  output = target;
  return (chord: Named, at: number, seconds: number) => schedule(context, target, chord, at, seconds);
}

export interface Timed { chord: Named; start: number; end: number }

const TICK = 25; // milliseconds
const AHEAD = 1.5; // seconds; chords are handed over early, so a busy page does not delay them

/** Play each chord on the beat of the recording, or `early` seconds before. Returns a function that stops. */
export function follow(player: Pick<Player, "timing">, chords: Timed[], early: number): () => void {
  let play: ReturnType<typeof newPlayer> | undefined;
  let next = 0;
  let before: Player["timing"] = null;
  let sound = sampled;
  const check = () => {
    const timing = player.timing;
    if (timing !== before || sampled !== sound) { // the recording jumped, stopped or started again, or the chords have another sound
      before = timing;
      sound = sampled;
      play = undefined;
      silence();
    }
    if (!timing) return;
    const { context } = getOutput();
    const { speed } = timing;
    const soon = Math.max(context.currentTime + 0.01, timing.at);
    const here = timing.from + (soon - timing.at) * speed;
    if (!play) {
      play = newPlayer("chords");
      next = chords.findIndex((c) => c.end > here + 0.05);
      if (next < 0) next = chords.length;
    }
    while (next < chords.length && chords[next].start <= Math.min(timing.reached, here + AHEAD * speed)) {
      const { chord, start, end } = chords[next++];
      const from = Math.max(start, here);
      play(chord, Math.max(soon, timing.at + (from - timing.from) / speed - early), (end - from) / speed);
    }
  };
  check();
  const timer = window.setInterval(check, TICK);
  return () => {
    clearInterval(timer);
    silence();
  };
}

const HIGHEST = 69;

/** The chord over its bass, in thirds. Where the ninth would stick out on top, it goes inside and takes the place of the root. */
export function upperNotes(root: number, quality: string): number[] {
  const steps = QUALITIES[quality][1];
  const notes = steps.map((step, i) => 48 + root + step + (i > 3 ? 12 : 0));
  if (notes.length < 5 || notes[4] <= HIGHEST) return notes;
  return [...notes.slice(1, 4), notes[4] - 12];
}

const LOUD = 0.12; // each note of the simple sound; the others are as loud as it

/**
 * A note fades at its own pace, whatever the chord lasts, and is let go when the chord ends. If the pace followed the length of the chord,
 * short ones would be gone right after their attack, and many in a row would sound much quieter than long ones.
 */
function schedule(audio: AudioContext, target: GainNode, { root, quality, bass }: Named, at: number, seconds: number) {
  if (root === null) return;
  const notes = [36 + (bass ?? root), ...upperNotes(root, quality)];
  const end = at + Math.max(seconds, 0.1);
  const release = sampled?.release ?? 0.05;
  for (const note of notes) {
    const volume = audio.createGain();
    volume.gain.setValueAtTime(0, at);
    volume.gain.linearRampToValueAtTime(sampled?.gain ?? LOUD, at + 0.005);
    if (!sampled) volume.gain.setTargetAtTime(0, at + 0.005, 0.6);
    volume.gain.setTargetAtTime(0, end, release);
    const voice = sampled ? sampled.voice(audio, note, at) : simpleVoice(audio, note, at);
    voice.connect(volume).connect(target);
    voice.stop(end + release * 7);
  }
}

function simpleVoice(audio: AudioContext, note: number, at: number) {
  const voice = audio.createOscillator();
  voice.type = "triangle";
  voice.frequency.value = 440 * 2 ** ((note - 69) / 12);
  voice.start(at);
  return voice;
}
