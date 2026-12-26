/**
 * Hears which note a voice sings with SwiftF0, a small network by Lars Nieradzik (MIT), written here by hand so that the page needs nothing else to run it.
 * tools/export_pitch.py writes its weights, and tools/pitch.c is the part where all the time goes. A note comes out for each HOP samples, and only waits for the next AHEAD hops.
 */
import { Spectrum } from "./fourier";

export const RATE = 16000; // samples in a second, as the network learned
export const HOP = 256;
const AHEAD = 2; // hops of what comes that a note waits for; the network was made for 10, which is late for a line that runs, and measured almost the same
const BEFORE = 6; // hops of what came before that it looks at
const WINDOWS = [1024, 2048, 512]; // samples of its three spectra, in its order
const LONGEST = 2048;
const BINS = 128;
const EDGE = 54; // zeros at each side of the bins, so that the widest kernel never leaves them
const WIDE = BINS + 2 * EDGE;
const NOTES = 95; // steps from the lowest pitch to the highest
const [LOWEST, HIGHEST] = [46.875, 2093.75]; // Hz
const TOGETHER = 8; // hops that are worked out at once at most
const PAGES = 64; // of 64 KB: room for the weights and for all that comes out of the layers for that many hops
const SILENT = 1e-3; // the network never learned what silence is

/** `note` is a MIDI number with decimals, and `sure` goes from 0 to 1: from a half on it is more a voice than not. */
export interface Heard { note: number; sure: number }

/** Bins of each channel with their zeros around, for one hop. All but the spectra are in the memory of the compiled part. */
type Frame = Float32Array;
type Convolve = (out: number, around: number, weights: number, offsets: number, from: number, to: number, tall: number, long: number, apart: number, bins: number, wide: number, edge: number) => void;
interface Layer { weights: number; offsets: number; from: number; to: number; tall: number; long: number; apart: number }

export class Ear {
  private ranges: Uint16Array;
  private shares: Float32Array;
  private layers: Layer[] = [];
  private memory = new WebAssembly.Memory({ initial: PAGES });
  private convolve: Convolve;
  /** Where the room for the results starts, and where the next one goes, in bytes. */
  private room = 0;
  private next = 0;
  private spectra = WINDOWS.map((size) => new Spectrum(size));
  /** The last samples, which start at sample `first` of what was heard. The first ones are made up. */
  private samples = new Float32Array(LONGEST);
  private first = -LONGEST;
  /** The spectra of the last hops, from hop `begin` on. The ones that still lacked samples are done again. */
  private seen: Frame[] = [];
  private begin = 0;
  private told = 0;

  constructor(model: ArrayBuffer, code: ArrayBuffer) {
    this.convolve = new WebAssembly.Instance(new WebAssembly.Module(code), { env: { memory: this.memory } }).exports.convolve as Convolve;
    this.ranges = new Uint16Array(model, 0, WINDOWS.length * BINS * 2);
    const values = new Float32Array(model, this.ranges.byteLength);
    let at = this.ranges.reduce((sum, row, i) => sum + (i % 2 ? row : -row), 0);
    this.shares = values.subarray(0, at);
    const layer = (from: number, to: number, tall: number, long: number, apart = 1) => {
      const weights = 4 * at;
      const offsets = 4 * (at += from * to * tall * long);
      at += to;
      this.layers.push({ weights, offsets, from, to, tall, long, apart });
    };
    layer(3, 12, 3, 3);
    // In pairs, each over the result of the one before.
    for (const [tall, long, apart] of [[7, 3, 1], [7, 1, 17], [5, 1, 27], [3, 1, 40], [3, 1, 48], [7, 3, 2]]) {
      layer(12, 12, tall, long, apart);
      layer(12, 12, tall, long, apart);
    }
    layer(12, 4, 3, 3);
    layer(4, 4, 5, 1);
    layer(4, 1, 1, 1);
    layer(5, 16, 1, 3);
    layer(16, 1, 1, 1);
    if (at !== values.length) throw new Error("the weights are of another network");
    new Float32Array(this.memory.buffer).set(values);
    this.room = Math.ceil(values.length / 4) * 16;
  }

  /** Takes the samples that follow, at RATE, and gives the notes that can be known by now, one for each hop. */
  hear(samples: Float32Array): Heard[] {
    const all = new Float32Array(this.samples.length + samples.length);
    all.set(this.samples);
    all.set(samples, this.samples.length);
    this.samples = all;
    const hops = Math.floor((this.first + all.length) / HOP);
    const [from, to] = [this.told, hops - AHEAD];
    if (to <= from) return [];
    // A spectrum looks as far ahead as half of its window. The ones that did not have all of it are done again.
    const whole = hops - LONGEST / 2 / HOP;
    for (let hop = this.begin + this.seen.length; hop < hops; hop++) this.seen.push(this.look(hop));
    const out: Heard[] = [];
    for (let hop = from; hop < to; hop += TOGETHER) out.push(...this.think(hop, Math.min(to, hop + TOGETHER), hops));
    this.told = to;
    const keep = Math.max(0, Math.min(to - BEFORE - 1, whole + 1));
    this.seen = this.seen.slice(Math.max(0, keep - this.begin), Math.max(0, whole + 1 - this.begin));
    this.begin = Math.max(this.begin, keep);
    const used = Math.max(0, Math.min(to, this.begin + this.seen.length) * HOP - LONGEST / 2 - this.first);
    this.samples = all.slice(used);
    this.first += used;
    return out;
  }

  /** How much of each pitch there is around a hop, in the three spectra. */
  private look(hop: number): Frame {
    const frame = new Float32Array(3 * WIDE);
    let share = 0;
    this.spectra.forEach((spectrum, s) => {
      const sizes = spectrum.of(this.samples, hop * HOP - this.first - WINDOWS[s] / 2);
      for (let bin = 0; bin < BINS; bin++) {
        let sum = 1e-8;
        for (let row = this.ranges[2 * (s * BINS + bin)]; row < this.ranges[2 * (s * BINS + bin) + 1]; row++) sum += sizes[row] * this.shares[share++];
        frame[s * WIDE + EDGE + bin] = Math.log(sum);
      }
    });
    return frame;
  }

  /** Room for a frame, with zeros. */
  private take(channels: number): Frame {
    const frame = new Float32Array(this.memory.buffer, this.next, channels * WIDE).fill(0);
    this.next += frame.byteLength;
    return frame;
  }

  /** One hop of the result of a layer. Hops that are not there count as zeros. */
  private pass({ weights, offsets, from, to, tall, long, apart }: Layer, input: Map<number, Frame>, hop: number, bins: number): Frame {
    const out = this.take(to);
    const around = new Uint32Array(this.memory.buffer, this.room, 4);
    for (let t = 0; t < long; t++) around[t] = input.get(hop + t - (long >> 1))?.byteOffset ?? 0;
    this.convolve(out.byteOffset, this.room, weights, offsets, from, to, tall, long, apart, bins, WIDE, EDGE);
    return out;
  }

  /** The notes of the hops between two, when there are samples up to a third. */
  private think(from: number, to: number, hops: number): Heard[] {
    this.next = this.room + 16;
    // Each layer that looks at the hops around needs one more of the layer before at each side.
    const run = (index: number, input: Map<number, Frame>, around: number, bins = BINS) => {
      const out = new Map<number, Frame>();
      for (let hop = Math.max(0, from - around); hop < Math.min(hops, to + around); hop++) out.set(hop, this.pass(this.layers[index], input, hop, bins));
      return out;
    };
    const seen = new Map<number, Frame>();
    for (let hop = Math.max(0, from - BEFORE - 1); hop < Math.min(hops, to + BEFORE + 1); hop++) {
      const frame = this.take(3);
      frame.set(this.seen[hop - this.begin]);
      seen.set(hop, frame);
    }
    let flow = lift(run(0, seen, 6));
    let around = 6;
    for (let pair = 0; pair < 6; pair++) {
      const tight = this.layers[1 + 2 * pair].long === 1 ? 0 : 1;
      const half = lift(run(1 + 2 * pair, flow, (around -= tight)));
      const more = run(2 + 2 * pair, half, (around -= tight));
      for (const [hop, frame] of more) {
        const before = flow.get(hop)!;
        for (let i = 0; i < frame.length; i++) frame[i] += before[i];
      }
      flow = lift(more);
    }
    const last = lift(run(13, flow, 1, NOTES));
    const signs = new Map<number, Frame>();
    for (const [hop, frame] of run(14, last, 1, NOTES)) {
      const sign = this.take(5);
      for (let c = 0; c < 4; c++) sign[c * WIDE + EDGE] = frame.subarray(c * WIDE + EDGE, c * WIDE + EDGE + NOTES).reduce((a, b) => Math.max(a, b));
      sign[4 * WIDE + EDGE] = seen.get(hop)!.reduce((a, b) => a + b) / (3 * BINS);
      signs.set(hop, sign);
    }
    const likely = run(15, last, 0, NOTES);
    const voiced = run(17, lift(run(16, signs, 0, 1)), 0, 1);
    const out: Heard[] = [];
    for (let hop = from; hop < to; hop++) {
      const start = hop * HOP - this.first;
      const quiet = this.samples.subarray(start, start + HOP).every((x) => Math.abs(x) < SILENT);
      out.push({ note: noteOf(likely.get(hop)!.subarray(EDGE, EDGE + NOTES)), sure: quiet ? 0 : 1 / (1 + Math.exp(-voiced.get(hop)![EDGE])) });
    }
    return out;
  }
}

/** The most likely step, corrected by how likely its neighbours are. */
function noteOf(likely: Float32Array): number {
  let best = 0;
  for (let step = 1; step < NOTES; step++) if (likely[step] > likely[best]) best = step;
  let [sum, all] = [0, 0];
  for (let step = Math.max(0, best - 1); step <= Math.min(NOTES - 1, best + 1); step++) {
    const share = Math.exp(likely[step] - likely[best]);
    sum += share * step;
    all += share;
  }
  const octaves = Math.log2(HIGHEST / LOWEST) * (sum / all / (NOTES - 1));
  return 69 + 12 * (Math.log2(LOWEST / 440) + octaves);
}

/** What is under zero becomes zero. */
function lift(frames: Map<number, Frame>) {
  for (const frame of frames.values()) for (let i = 0; i < frame.length; i++) if (frame[i] < 0) frame[i] = 0;
  return frames;
}
