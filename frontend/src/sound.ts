import { QUALITIES, type Chord } from "./music";

let context: AudioContext | undefined;

/** Play a chord softly, bass note first, to compare it with the recording. */
export function playChord({ root, quality, bass }: Pick<Chord, "root" | "quality" | "bass">) {
  if (root === null) return;
  context ??= new AudioContext();
  void context.resume();
  const now = context.currentTime;
  const notes = [36 + (bass ?? root), ...QUALITIES[quality][1].map((step, i) => 48 + root + step + (i > 3 ? 12 : 0))];
  for (const [i, note] of notes.entries()) {
    const voice = context.createOscillator();
    const volume = context.createGain();
    const start = now + i * 0.02;
    voice.type = "triangle";
    voice.frequency.value = 440 * 2 ** ((note - 69) / 12);
    volume.gain.setValueAtTime(0, start);
    volume.gain.linearRampToValueAtTime(0.12, start + 0.02);
    volume.gain.exponentialRampToValueAtTime(0.0005, start + 1.8);
    voice.connect(volume).connect(context.destination);
    voice.start(start);
    voice.stop(start + 1.9);
  }
}
