import { QUALITIES, type Chord } from "./music";
import type { Player } from "./player";

type Named = Pick<Chord, "root" | "quality" | "bass">;

interface Output { context: AudioContext; recording: GainNode; chords: GainNode }

let ready: Output | undefined;
let output: GainNode | undefined;
let chordLevel = 0;
let recordingLevel = 1;

/** The recording and the chords go through the same output, each with its own volume. */
export function getOutput(): Output {
  if (!ready) {
    const context = new AudioContext();
    const recording = context.createGain();
    const chords = context.createGain();
    recording.connect(context.destination);
    chords.connect(context.destination);
    ready = { context, recording, chords };
    setChordLevel(chordLevel);
    setRecordingLevel(recordingLevel);
    // Otherwise the silent mode of an iPad silences everything.
    const session = (navigator as { audioSession?: { type: string } }).audioSession;
    if (session) session.type = "playback";
  }
  return ready;
}

/** Let the output sound. It has to come from a click. */
export function wake() {
  getOutput().context.resume().catch(() => undefined); // the player notices when it does not sound
}

const LOUDEST = 1.6;

/** Set how loud the chords sound, from 0 to 1. With them turned off, a chord someone asks to hear still sounds. */
export function setChordLevel(level: number) {
  chordLevel = level;
  if (ready) ready.chords.gain.value = (level || 0.6) * LOUDEST;
}

/** Set how loud the recording sounds, from 0 to 1. */
export function setRecordingLevel(level: number) {
  recordingLevel = level;
  if (ready) ready.recording.gain.value = level;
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
  const play = newPlayer();
  let at = getOutput().context.currentTime;
  for (const { chord, seconds } of list) {
    play(chord, at, seconds);
    at += seconds;
  }
}

/** Silence the previous chords and return a function that plays one at a second of the audio clock. */
function newPlayer() {
  const { context, chords } = getOutput();
  silence();
  const target = context.createGain();
  target.connect(chords);
  output = target;
  return (chord: Named, at: number, seconds: number) => schedule(context, target, chord, at, seconds);
}

export interface Timed { chord: Named; start: number; end: number }

const TICK = 25; // milliseconds
const AHEAD = 1.5; // seconds; chords are handed over early, so a busy page does not delay them

/** Play each chord on the beat of the recording, or `early` seconds before. Returns a function that stops. */
export function follow(player: Pick<Player, "timing">, chords: Timed[], early: number): () => void {
  const { context } = getOutput();
  let play: ReturnType<typeof newPlayer> | undefined;
  let next = 0;
  let before: Player["timing"] = null;
  const check = () => {
    const timing = player.timing;
    if (timing !== before) { // the recording jumped, stopped or started again
      before = timing;
      play = undefined;
      silence();
    }
    if (!timing) return;
    const { speed } = timing;
    const soon = Math.max(context.currentTime + 0.01, timing.at);
    const here = timing.from + (soon - timing.at) * speed;
    if (!play) {
      play = newPlayer();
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

function schedule(audio: AudioContext, target: GainNode, { root, quality, bass }: Named, at: number, seconds: number) {
  if (root === null) return;
  const notes = [36 + (bass ?? root), ...upperNotes(root, quality)];
  const end = at + Math.max(seconds, 0.1);
  for (const note of notes) {
    const voice = audio.createOscillator();
    const volume = audio.createGain();
    voice.type = "triangle";
    voice.frequency.value = 440 * 2 ** ((note - 69) / 12);
    volume.gain.setValueAtTime(0, at);
    volume.gain.linearRampToValueAtTime(0.12, at + 0.005);
    volume.gain.exponentialRampToValueAtTime(0.0005, end);
    voice.connect(volume).connect(target);
    voice.start(at);
    voice.stop(end + 0.1);
  }
}
