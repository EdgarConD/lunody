import { QUALITIES, type Chord } from "./music";

type Named = Pick<Chord, "root" | "quality" | "bass">;

let context: AudioContext | undefined;
let output: GainNode | undefined;

export function wake(): AudioContext {
  context ??= new AudioContext();
  void context.resume();
  return context;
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
  const audio = wake();
  silence();
  output = audio.createGain();
  output.connect(audio.destination);
  let start = audio.currentTime;
  for (const { chord, seconds } of list) {
    schedule(audio, output, chord, start, seconds);
    start += seconds;
  }
}

function schedule(audio: AudioContext, target: GainNode, { root, quality, bass }: Named, at: number, seconds: number) {
  if (root === null) return;
  const notes = [36 + (bass ?? root), ...QUALITIES[quality][1].map((step, i) => 48 + root + step + (i > 3 ? 12 : 0))];
  for (const [i, note] of notes.entries()) {
    const voice = audio.createOscillator();
    const volume = audio.createGain();
    const start = at + i * 0.02;
    const end = at + Math.max(seconds, 0.3);
    voice.type = "triangle";
    voice.frequency.value = 440 * 2 ** ((note - 69) / 12);
    volume.gain.setValueAtTime(0, start);
    volume.gain.linearRampToValueAtTime(0.12, start + 0.02);
    volume.gain.exponentialRampToValueAtTime(0.0005, end);
    voice.connect(volume).connect(target);
    voice.start(start);
    voice.stop(end + 0.1);
  }
}
