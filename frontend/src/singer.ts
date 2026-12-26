import { getOutput, wake } from "./sound";
import type { SungNote } from "./music";

/** Where the voice of the person was at a moment of the song. `note` is a MIDI number with decimals, moved to the octave of the singer, or null in silence. */
export interface Point { time: number; note: number | null; good: boolean }
export type Listening = "off" | "asking" | "on";

const QUIET = 0.008; // under this it is the room and not a voice
const [LOWEST, HIGHEST] = [70, 1100]; // Hz
const CLEAR = 0.15; // how different two turns of the wave can be in a clear note
const EVERY = 24; // milliseconds between looks
const LATE = 0.045; // seconds from singing to having it here
const RIGHT = 1; // semitones from the note that still count as in tune
const MEMORY = 20; // seconds of the line that are kept

/** The pitch of a piece of sound, as a MIDI number with decimals, or null if there is no clear one. It is the YIN method. */
export function pitchOf(samples: Float32Array, rate: number): number | null {
  let power = 0;
  for (const x of samples) power += x * x;
  if (Math.sqrt(power / samples.length) < QUIET) return null;
  // Half of the samples are enough for a voice, and take a quarter of the work.
  const half = new Float32Array(samples.length >> 1);
  for (let i = 0; i < half.length; i++) half[i] = (samples[2 * i] + samples[2 * i + 1]) / 2;
  const speed = rate / 2;
  const longest = Math.min(half.length >> 1, Math.floor(speed / LOWEST));
  const span = half.length - longest;
  const differs = new Float32Array(longest + 1).fill(1);
  let sum = 0;
  for (let lag = 1; lag <= longest; lag++) {
    let total = 0;
    for (let i = 0; i < span; i++) total += (half[i] - half[i + lag]) ** 2;
    sum += total;
    if (sum) differs[lag] = (total * lag) / sum;
  }
  for (let lag = Math.max(2, Math.floor(speed / HIGHEST)); lag < longest; lag++) {
    if (differs[lag] > CLEAR) continue;
    while (lag + 1 < longest && differs[lag + 1] < differs[lag]) lag++;
    const [before, here, after] = [differs[lag - 1], differs[lag], differs[lag + 1]];
    const bend = before - 2 * here + after;
    return 69 + 12 * Math.log2(speed / (lag + (bend ? (before - after) / (2 * bend) : 0)) / 440);
  }
  return null;
}

/** The note that is sung at a moment, if any. */
const noteAt = (notes: SungNote[], time: number) => notes.find((n) => n.start <= time && time < n.end);

/** Adds what was heard to the line. Any octave is good, so that everybody can sing any song. */
export function follow(line: Point[], notes: SungNote[], time: number, heard: number | null): Point[] {
  const kept = line.filter((p) => p.time < time && p.time > time - MEMORY); // after a jump back it starts again from there
  const target = noteAt(notes, time);
  const near = target?.note ?? kept.findLast((p) => p.note !== null)?.note ?? 67;
  const note = heard === null ? null : heard + 12 * Math.round((near - heard) / 12);
  return [...kept, { time, note, good: Boolean(target) && note !== null && Math.abs(note - target!.note) <= RIGHT }];
}

/** The parts of the line to draw apart: it is cut in the silences and in the leaps, and where it goes in or out of tune. */
export function strokes(line: Point[]): { good: boolean; points: { time: number; note: number }[] }[] {
  const out: { good: boolean; points: { time: number; note: number }[] }[] = [];
  let before: Point | null = null;
  for (const point of line) {
    const { time, note, good } = point;
    if (note === null) { before = null; continue; }
    const joined = before && time - before.time < 0.25 && Math.abs(note - before.note!) < 5;
    if (!joined) out.push({ good, points: [{ time, note }] });
    else if (out[out.length - 1].good === good) out[out.length - 1].points.push({ time, note });
    else out.push({ good, points: [{ time: before!.time, note: before!.note! }, { time, note }] });
    before = point;
  }
  return out;
}

/** The microphone and the line it draws. Nothing is recorded or leaves the page. */
export class Singer {
  state: Listening = "off";
  problem = "";
  /** The note of now, as it was sung, or null. */
  note: number | null = null;
  line: Point[] = [];
  /** Looks while the song had a note, and how many were in tune. */
  total = 0;
  hits = 0;

  private stream: MediaStream | null = null;
  private nodes: AudioNode[] = [];
  private ear: AnalyserNode | null = null;
  private samples = new Float32Array(2048);
  private recent: (number | null)[] = [];
  private heard = 0;

  constructor(private changed: () => void) {}

  /** Call it from a click. */
  async start() {
    Object.assign(this, { problem: "", note: null, line: [], total: 0, hits: 0, recent: [] });
    if (!navigator.mediaDevices?.getUserMedia) {
      // Browsers only lend it to the computer itself or through https.
      return this.fail(isSecureContext ? "Este navegador no da acceso al micrófono." : "El navegador solo presta el micrófono en la computadora donde está Harmoscope. Desde otro dispositivo haría falta una conexión segura.");
    }
    this.state = "asking";
    this.changed();
    wake();
    try {
      session("play-and-record");
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: false, autoGainControl: false } });
      if (this.state !== "asking") return stream.getTracks().forEach((track) => track.stop());
      const { context } = getOutput();
      const source = context.createMediaStreamSource(stream);
      const ear = context.createAnalyser();
      ear.fftSize = this.samples.length;
      // Safari only works on what reaches the output, so it does, in silence.
      const mute = context.createGain();
      mute.gain.value = 0;
      source.connect(ear).connect(mute).connect(context.destination);
      stream.getAudioTracks()[0].addEventListener("ended", () => this.stop());
      Object.assign(this, { stream, ear, nodes: [source, ear, mute], state: "on" });
      wake();
      this.changed();
    } catch (reason) {
      const { name } = reason as DOMException;
      this.fail(name === "NotFoundError" ? "No se encontró ningún micrófono conectado."
        : name === "NotReadableError" ? "Otro programa está usando el micrófono. Ciérralo y vuelve a intentarlo."
        : "El navegador no tiene permiso para usar el micrófono. Actívalo junto a la dirección de la página y vuelve a tocar Cantar.");
    }
  }

  private fail(problem: string) {
    this.stop();
    this.problem = problem;
    this.changed();
  }

  stop() {
    this.stream?.getTracks().forEach((track) => track.stop());
    this.nodes.forEach((node) => node.disconnect());
    if (this.state !== "off") session("playback");
    Object.assign(this, { stream: null, nodes: [], ear: null, state: "off", problem: "", note: null });
    this.changed();
  }

  /** Listens now, if it is time. `time` is the second of the song that is heard, or null while it is stopped: then there is a note but no line. */
  listen(time: number | null, notes: SungNote[]) {
    const now = performance.now();
    if (!this.ear || now - this.heard < EVERY) return;
    this.heard = now;
    this.ear.getFloatTimeDomainData(this.samples);
    const found = pitchOf(this.samples, this.ear.context.sampleRate);
    // The middle one of the last three takes out the lone jumps.
    this.recent = [...this.recent.slice(-2), found];
    const known = this.recent.filter((n) => n !== null).sort((a, b) => a - b);
    this.note = found === null || known.length < 2 ? null : known[known.length >> 1];
    if (time !== null) {
      const at = time - LATE;
      this.line = follow(this.line, notes, at, this.note);
      if (noteAt(notes, at)) {
        this.total++;
        if (this.line[this.line.length - 1].good) this.hits++;
      }
    }
    this.changed();
  }
}

/** On an iPad, whether the sound also comes in. */
function session(type: "playback" | "play-and-record") {
  const { audioSession } = navigator as { audioSession?: { type: string } };
  if (audioSession) audioSession.type = type;
}
