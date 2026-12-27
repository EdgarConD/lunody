import code from "../../chordmaker/models/swiftf0.wasm?url";
import model from "../../chordmaker/models/swiftf0.bin?url";
import type { SungNote } from "./music";
import type { Start, Told } from "./listener";
import type { Player } from "./player";
import { catchUp, getOutput, holdOutput, wake } from "./sound";
import tapUrl from "./tap.ts?worker&url";
import { tr } from "./translate";

/** Where the voice of the person was at a moment of the song. `note` is a MIDI number with decimals, moved to the octave of the singer, or null in silence. */
export interface Point { time: number; note: number | null; good: boolean }
export type Listening = "off" | "asking" | "on";

const UNABLE = "No se pudo empezar a escuchar. Recarga la página y vuelve a intentarlo. Si sigue igual, actualiza el navegador.";

const LATE = 0.02; // seconds from singing to the page having the sound, which browsers do not tell
const RIGHT = 1; // semitones from the note that still count as in tune
const LOOSE = 0.08; // seconds that a note can come early or late
const MEMORY = 20; // seconds of the line that are kept
const EVIDENCE = 40; // sung notes, some 0.6 seconds, that say in which octave the person sings
const GAP = 0.08; // seconds without a note that do not cut the line: a consonant, or a moment of doubt
const LEAP = 13; // semitones that do cut it
const BRIEF = 3; // points; what lasts less is not drawn
const STEADY = 0.65; // semitones that the note has to move to change its name

/** How far a note is from another, in semitones, whatever their octaves. */
const apart = (a: number, b: number) => Math.abs(a - b - 12 * Math.round((a - b) / 12));

/** Moves what a person sings to the octave of the song, so that everybody can sing any song. It moves the whole voice and not each note, so that a run up or down is never broken. */
export class Octave {
  private shift: number | null = null;
  private asked: number[] = [];

  /** Adds what was heard to the line. */
  follow(line: Point[], notes: SungNote[], time: number, heard: number | null): Point[] {
    const kept = line.filter((p) => p.time < time && p.time > time - MEMORY); // after a jump back it starts again from there
    if (heard === null) return [...kept, { time, note: null, good: false }];
    const targets = notes.filter((n) => n.start - LOOSE <= time && time < n.end + LOOSE);
    if (targets.length) {
      const best = 12 * Math.round((targets[0].note - heard) / 12);
      this.asked = [...this.asked.slice(1 - EVIDENCE), best];
      // Another octave has to win clearly. What was just drawn goes with it.
      const votes = this.asked.filter((one) => one === best).length;
      if (this.shift !== null && best !== this.shift && this.asked.length === EVIDENCE && votes > EVIDENCE * 0.65) {
        const since = kept.length - EVIDENCE;
        kept.forEach((p, i) => { if (i >= since && p.note !== null) kept[i] = { ...p, note: p.note + best - this.shift! }; });
        this.shift = best;
      }
      this.shift ??= best;
    }
    const near = kept.findLast((p) => p.note !== null)?.note ?? 67;
    const note = heard + (this.shift ?? 12 * Math.round((near - heard) / 12));
    return [...kept, { time, note, good: targets.some((n) => apart(heard, n.note) <= RIGHT) }];
  }
}

/** The parts of the line to draw apart: it is cut in the silences, and changes color where it goes in or out of tune. */
export function strokes(line: Point[]): { good: boolean; points: { time: number; note: number }[] }[] {
  const runs: { time: number; note: number; good: boolean }[][] = [];
  for (const { time, note, good } of line) {
    if (note === null) continue;
    const run = runs[runs.length - 1];
    const before = run?.[run.length - 1];
    if (before && time - before.time < GAP && Math.abs(note - before.note) < LEAP) run.push({ time, note, good });
    else runs.push([{ time, note, good }]);
  }
  const out: ReturnType<typeof strokes> = [];
  for (const run of runs) {
    if (run.length < BRIEF) continue;
    run.forEach(({ time, note, good }, i) => {
      const last = out[out.length - 1];
      if (i && last.good === good) last.points.push({ time, note });
      else out.push({ good, points: i ? [{ time: run[i - 1].time, note: run[i - 1].note }, { time, note }] : [{ time, note }] });
    });
  }
  return out;
}

/** The microphone and the line it draws. Nothing is recorded or leaves the page. */
export class Singer {
  state: Listening = "off";
  problem = "";
  /** The problem is that the page did not come through https. */
  insecure = false;
  /** The note of now, as it was sung, or null. It is a whole MIDI number. */
  note: number | null = null;
  line: Point[] = [];
  /** Looks while the song had a note, and how many were in tune. */
  total = 0;
  hits = 0;
  /** The microphone hears the song. */
  echo = false;
  player: Player | null = null;
  notes: SungNote[] = [];

  private stream: MediaStream | null = null;
  private source: MediaStreamAudioSourceNode | null = null;
  private tap: AudioWorkletNode | null = null;
  private worker: Worker | null = null;
  private octave = new Octave();

  constructor(private changed: () => void) {}

  /** Call it from a click. */
  async start() {
    Object.assign(this, { problem: "", insecure: false, note: null, line: [], total: 0, hits: 0, echo: false, octave: new Octave() });
    if (!navigator.mediaDevices?.getUserMedia) return this.fail(tr(isSecureContext ? "Este navegador no da acceso al micrófono." : "Aquí el navegador solo presta el micrófono con la conexión segura."), !isSecureContext);
    this.state = "asking";
    this.changed();
    if (this.player?.paused) catchUp();
    holdOutput(true);
    wake();
    try {
      session("play-and-record");
      // As it is. What browsers do to clean a call takes long notes for noise, and the voice for an echo of the song, and what is left of it is not enough.
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
      if (this.state !== "asking") return stream.getTracks().forEach((track) => track.stop());
      this.stream = stream;
      stream.getAudioTracks()[0].addEventListener("ended", () => { if (this.stream === stream) this.stop(); });
    } catch (reason) {
      const { name } = reason as DOMException;
      return this.fail(tr(name === "NotFoundError" ? "No se encontró ningún micrófono conectado."
        : name === "NotReadableError" ? "Otro programa está usando el micrófono. Ciérralo y vuelve a intentarlo."
        : "El navegador no tiene permiso para usar el micrófono. Actívalo junto a la dirección de la página y vuelve a tocar el micrófono."));
    }
    try {
      await this.listen();
    } catch {
      return this.fail(tr(UNABLE));
    }
  }

  private async listen() {
    const { context, recording, chords } = getOutput();
    const [weights, compiled] = await Promise.all([bytes(model), bytes(code), context.audioWorklet.addModule(tapUrl)]);
    if (this.state !== "asking") return;
    // Safari only works on what reaches the output, so it does, in silence.
    this.tap = new AudioWorkletNode(context, "tap", { numberOfInputs: 2, numberOfOutputs: 1 });
    this.tap.connect(context.destination);
    for (const one of [recording, chords]) one.connect(this.tap, 0, 1); // before anything that can fail, because stop() takes them apart
    this.source = context.createMediaStreamSource(this.stream!);
    this.source.connect(this.tap, 0, 0);
    this.worker = new Worker(new URL("./listener.ts", import.meta.url), { type: "module" });
    this.worker.onmessage = ({ data }: MessageEvent<Told>) => this.hear(data);
    this.worker.onerror = () => this.fail(tr(UNABLE));
    const { port1, port2 } = new MessageChannel();
    this.tap.port.postMessage(port1, [port1]);
    this.worker.postMessage({ rate: context.sampleRate, model: weights, code: compiled, tap: port2 } satisfies Start, [weights, compiled, port2]);
    this.state = "on";
    wake();
    this.changed();
  }

  private fail(problem: string, insecure = false) {
    this.stop();
    Object.assign(this, { problem, insecure });
    this.changed();
  }

  stop() {
    holdOutput(false);
    this.stream?.getTracks().forEach((track) => track.stop());
    this.source?.disconnect();
    if (this.tap) {
      const { recording, chords } = getOutput();
      for (const one of [recording, chords]) one.disconnect(this.tap);
      this.tap.port.postMessage(null);
      this.tap.disconnect();
    }
    this.worker?.terminate();
    if (this.state !== "off") session("playback");
    Object.assign(this, { stream: null, source: null, tap: null, worker: null, state: "off", problem: "", insecure: false, note: null, echo: false });
    this.changed();
  }

  /** While the song is stopped there is a note but no line. */
  private hear({ from, every, notes, echo }: Told) {
    notes.forEach((heard, i) => {
      if (heard === null) this.note = null;
      else if (this.note === null || Math.abs(heard - this.note) > STEADY) this.note = Math.round(heard);
      const time = this.player?.secondAt(from + i * every - LATE) ?? null;
      if (time === null) return;
      this.line = this.octave.follow(this.line, this.notes, time, heard);
      if (this.notes.some((n) => n.start <= time && time < n.end)) {
        this.total++;
        if (this.line[this.line.length - 1].good) this.hits++;
      }
    });
    this.echo = echo;
    this.changed();
  }
}

async function bytes(url: string) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(response.statusText);
  return response.arrayBuffer();
}

/** On an iPad, whether the sound also comes in. */
function session(type: "playback" | "play-and-record") {
  const { audioSession } = navigator as { audioSession?: { type: string } };
  if (audioSession) audioSession.type = type;
}
