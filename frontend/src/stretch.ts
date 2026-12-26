/** Two channels of samples. */
export type Stereo = [Float32Array, Float32Array];

const HOP = 0.04; // seconds between the pieces that are joined; each lasts twice as long
const REACH = 0.012; // seconds a piece may move so that it continues the one before: half a period of the lowest bass
const COARSE = 4; // the first search looks at one of every four samples

/**
 * Slows a recording down without changing its pitch, by joining overlapping pieces of it where their waves match (WSOLA). Every piece is placed from the
 * start, not from the one before, so the result never drifts from the original times.
 * `read` gives samples from a frame on, or null while they are not there yet. Then `next` also gives null and can be called again.
 */
export class Stretch {
  private readonly hop: number;
  private readonly reach: number;
  private readonly rise: Float32Array;
  private count = 0;
  private before = 0;
  private tail: Stereo | null = null;

  constructor(private from: number, private speed: number, rate: number, private read: (start: number, frames: number) => Stereo | null) {
    this.hop = Math.round(HOP * rate);
    this.reach = Math.round(REACH * rate);
    this.rise = Float32Array.from({ length: this.hop }, (_, i) => 0.5 - 0.5 * Math.cos((Math.PI * (i + 0.5)) / this.hop));
  }

  /** The next stretch of slowed sound, always of the same length. */
  next(): Stereo | null {
    const { hop, reach, rise, tail } = this;
    // The middle of a piece is what is heard most, so that is the part that goes in its exact place.
    const place = Math.round(this.from + (this.count + 1) * hop * this.speed - hop);
    const around = this.read(place - reach, 2 * (hop + reach));
    const natural = tail && this.read(this.before + hop, hop);
    if (!around || (tail && !natural)) return null;
    const shift = natural ? bestShift(mono(natural), mono(around), 2 * reach) : reach;
    const out: Stereo = [new Float32Array(hop), new Float32Array(hop)];
    const rest: Stereo = [new Float32Array(hop), new Float32Array(hop)];
    for (const side of [0, 1]) {
      const piece = around[side];
      for (let i = 0; i < hop; i++) {
        out[side][i] = tail ? tail[side][i] + piece[shift + i] * rise[i] : piece[shift + i];
        rest[side][i] = piece[shift + hop + i] * (1 - rise[i]);
      }
    }
    this.before = place - reach + shift;
    this.tail = rest;
    this.count++;
    return out;
  }
}

const mono = ([left, right]: Stereo) => left.map((v, i) => v + right[i]);

/** Where in `around`, from 0 to `last`, the wave looks most like `natural`. */
function bestShift(natural: Float32Array, around: Float32Array, last: number): number {
  const search = (first: number, end: number, step: number) => {
    let best = first;
    let most = -Infinity;
    for (let shift = first; shift <= end; shift += step) {
      let match = 0;
      let energy = 1e-9;
      for (let i = 0; i < natural.length; i += step) {
        const v = around[shift + i];
        match += natural[i] * v;
        energy += v * v;
      }
      const likeness = match / Math.sqrt(energy);
      if (likeness > most) {
        most = likeness;
        best = shift;
      }
    }
    return best;
  };
  const near = search(0, last, COARSE);
  return search(Math.max(0, near - COARSE + 1), Math.min(last, near + COARSE - 1), 1);
}
