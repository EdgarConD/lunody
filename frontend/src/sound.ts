import { QUALITIES, type Chord } from "./music";

type Named = Pick<Chord, "root" | "quality" | "bass">;

let context: AudioContext | undefined;
let output: GainNode | undefined;
let chordsOut: GainNode | undefined;
let chordLevel = 0;

/** The recording once its sound passes through here, with its own volume. */
const recordings = new WeakMap<HTMLMediaElement, GainNode>();

export function wake(): AudioContext {
  if (!context) {
    context = new AudioContext();
    chordsOut = context.createGain();
    chordsOut.gain.value = chordGain();
    chordsOut.connect(context.destination);
    // Otherwise the silent mode of an iPad also silences the chords.
    const session = (navigator as { audioSession?: { type: string } }).audioSession;
    if (session) session.type = "playback";
  }
  void context.resume();
  return context;
}

const LOUDEST = 1.6;
/** With the chords turned off, a chord someone asks to hear still sounds. */
const chordGain = () => (chordLevel || 0.6) * LOUDEST;

/** Set how loud the chords sound, from 0 to 1. */
export function setChordLevel(level: number) {
  chordLevel = level;
  if (chordsOut) chordsOut.gain.value = chordGain();
}

/**
 * Set how loud the recording sounds, from 0 to 1, and whether chords sound with it. Safari ignores `volume` on an iPad and stops a hidden player that is
 * `muted`, so the sound goes through the same output as the chords. That also keeps both in time on any speaker.
 */
export function setRecordingLevel(media: HTMLMediaElement, level: number, withChords: boolean) {
  let gain = recordings.get(media);
  if (!gain) {
    if (level === 1 && !withChords) return;
    const audio = wake();
    gain = audio.createGain();
    audio.createMediaElementSource(media).connect(gain).connect(audio.destination);
    recordings.set(media, gain);
  }
  gain.gain.value = level;
}

/** Fade out whatever chord still sounds. */
export function silence() {
  if (!context || !output) return;
  const old = output;
  old.gain.setTargetAtTime(0, context.currentTime, 0.03);
  setTimeout(() => old.disconnect(), 300);
  output = undefined;
}

/** Play a chord softly, bass note first, to compare it with the recording. */
export function playChord(chord: Named, seconds = 1.8) {
  playChords([{ chord, seconds }]);
}

export function playChords(list: { chord: Named; seconds: number }[]) {
  const play = newPlayer();
  let wait = 0;
  for (const { chord, seconds } of list) {
    play(chord, wait, seconds);
    wait += seconds;
  }
}

/** Silence the previous chords and return a function that plays one after `wait` seconds. */
function newPlayer() {
  const audio = wake();
  silence();
  const target = audio.createGain();
  target.connect(chordsOut!);
  output = target;
  return (chord: Named, wait: number, seconds: number) => schedule(audio, target, chord, audio.currentTime + wait, seconds);
}

export interface Timed { chord: Named; start: number; end: number }

const TICK = 25; // milliseconds
const AHEAD = 0.12; // seconds; chords are handed over early so that they start on the beat and not after it

/** Measured: slowed down, Chrome and Edge let the recording out this much sooner than they report, times the slowdown. */
const SLOW_LEAD = /Chrome\//.test(navigator.userAgent) ? 0.165 : 0;

/** Play each chord as the recording reaches it, or `early` seconds before. Returns a function that stops. */
export function follow(media: HTMLMediaElement, chords: Timed[], speed: number, early: number): () => void {
  const lead = early + SLOW_LEAD * (1 - speed);
  let play: ReturnType<typeof newPlayer> | undefined;
  let next = 0;
  let before = media.currentTime;
  let checked = performance.now();
  const timer = window.setInterval(() => {
    const now = media.currentTime;
    const clock = performance.now();
    const jumped = Math.abs(now - before - ((clock - checked) / 1000) * speed) > 0.15;
    const moving = now > before;
    before = now;
    checked = clock;
    if (jumped) {
      silence();
      play = undefined;
    }
    if (!moving || media.seeking) return; // it takes a moment to start after play or a jump
    if (!play) {
      play = newPlayer();
      next = chords.findIndex((c) => c.end > now + 0.05);
      if (next < 0) next = chords.length;
    }
    while (next < chords.length && chords[next].start <= now + (AHEAD + Math.max(0, lead)) * speed) {
      const { chord, start, end } = chords[next++];
      const from = Math.max(start, now);
      play(chord, Math.max(0, (from - now) / speed - lead), (end - from) / speed);
    }
  }, TICK);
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
