/** What is done with the sound of the microphone before and around the network that hears the notes. Nothing here knows of the page, so that it can run apart from it and be tested. */
import { Fourier, Spectrum } from "./fourier";
import { Ear, HOP, RATE } from "./pitch";

const SURE = 0.6; // from here on it is a voice; a half is already more yes than no, but breaths get there

const [LOWEST, HIGHEST] = [33, 90]; // MIDI numbers that people sing, from A1 to F#6

const REACH = 11; // samples of the slower sound at each side that make a new one
const PHASES = 64; // places between two samples

/** Brings the sound to another number of samples a second, piece by piece. */
export class Resampler {
  private kept: Float32Array;
  /** Where the next sample is, counted in the ones kept. */
  private at: number;
  private step: number;
  private reach: number;
  private taps: Float32Array[];

  constructor(from: number, to: number) {
    this.step = from / to;
    const reach = (this.reach = this.at = Math.ceil(REACH * Math.max(1, this.step)));
    this.kept = new Float32Array(reach);
    const cut = Math.min(1, to / from) * 0.92; // a little under the half of the slower one, where the filter still falls
    this.taps = Array.from({ length: PHASES }, (_, phase) => {
      const row = Float32Array.from({ length: 2 * reach }, (_, i) => {
        const x = i - reach + 1 - phase / PHASES;
        const turn = Math.PI * cut * x;
        return Math.abs(x) >= reach ? 0 : (x ? Math.sin(turn) / turn : 1) * cut * Math.cos((Math.PI * x) / (2 * reach)) ** 2;
      });
      const sum = row.reduce((a, b) => a + b);
      return row.map((x) => x / sum);
    });
  }

  take(samples: Float32Array): Float32Array {
    const all = join(this.kept, samples);
    const { reach } = this;
    const out: number[] = [];
    let at = this.at;
    for (; at + reach < all.length; at += this.step) {
      const whole = Math.floor(at);
      const row = this.taps[Math.floor((at - whole) * PHASES)];
      let sum = 0;
      for (let i = 0; i < row.length; i++) sum += row[i] * all[whole - reach + 1 + i];
      out.push(sum);
    }
    const used = Math.floor(at) - reach;
    this.kept = all.slice(used);
    this.at = at - used;
    return Float32Array.from(out);
  }
}
const TYPICAL = 0.01; // how loud a voice is until it is known. A loud one is known at once, and a quiet one takes a while
const WANTED = 0.1;
const [LEAST, MOST] = [0.5, 30]; // times it can be made louder
const FORGET = 0.5 ** (HOP / RATE / 8); // a loud moment counts half after 8 seconds

/** Makes a quiet microphone as loud as the network needs, without following the voice up and down. */
export class Level {
  /** How loud the voice is in the microphone. */
  loud = TYPICAL;

  even(samples: Float32Array): Float32Array {
    for (let i = 0; i < samples.length; i += HOP) {
      const now = loudness(samples.subarray(i, i + HOP));
      this.loud = Math.max(this.loud * FORGET, WANTED / MOST, now > this.loud ? this.loud + (now - this.loud) * 0.3 : 0);
    }
    const times = Math.min(MOST, Math.max(LEAST, WANTED / this.loud));
    return samples.map((x) => x * times);
  }
}

const SLOW = 4000; // samples in a second that are enough to compare the microphone and the song
const LOOK = 8192;
const LATEST = 0.5 * SLOW; // the song reaches the microphone before this
const CLEAR = 6; // how much one delay has to stand out from the others, twice in a row
const FAINT = 0.0015; // an echo quieter than this is not heard as a voice
const SHARE = 0.05; // nor one this much quieter than the voice

/** Whether the microphone hears the song, because it sounds through speakers. The same sound comes in again with one delay, whatever the person sings. */
export class Echo {
  private mine = new Float32Array(LOOK);
  private song = new Float32Array(LOOK);
  private fresh = 0;
  private before = -1;
  private fourier = new Fourier(2 * LOOK);

  /** Seconds the song takes to come in, if it is heard now, or null. It takes the same moments of both, at SLOW, and how loud the voice is. */
  heard(mine: Float32Array, song: Float32Array, loud: number): number | null {
    this.mine = join(this.mine, mine).slice(-LOOK);
    this.song = join(this.song, song).slice(-LOOK);
    this.fresh += mine.length;
    if (this.fresh < SLOW) return null;
    this.fresh = 0;
    const { delay, peak } = this.compare();
    const again = peak > CLEAR && Math.abs(delay - this.before) <= 0.002 * SLOW;
    this.before = peak > CLEAR ? delay : -1;
    return again && loudness(this.mine) > Math.max(FAINT, loud * SHARE) ? delay / SLOW : null;
  }

  private compare() {
    const { fourier, mine, song } = this;
    const size = 2 * LOOK;
    if (loudness(song) < 1e-4 || loudness(mine) < 1e-5) return { delay: -1, peak: 0 };
    // Both go in one transform, as its two parts, and come apart by symmetry. They are made alike in loudness, so that neither is lost beside the other.
    const [real, other] = [new Float64Array(size), new Float64Array(size)];
    const [a, b] = [1 / loudness(mine), 1 / loudness(song)];
    for (let i = 0; i < LOOK; i++) {
      const soft = Math.sin((Math.PI * i) / LOOK) ** 2;
      real[i] = mine[i] * a * soft;
      other[i] = song[i] * b * soft;
    }
    fourier.run(real, other);
    // Only the phase counts: a low note that both have says nothing of the delay.
    const [r, o] = [new Float64Array(size), new Float64Array(size)];
    const [lowest, highest] = [100, 1900].map((hz) => Math.round((hz * size) / SLOW));
    for (let k = lowest; k < highest; k++) {
      const m = size - k;
      const [mr, mo] = [real[k] + real[m], other[k] - other[m]];
      const [sr, so] = [other[k] + other[m], real[m] - real[k]];
      const [x, y] = [mr * sr + mo * so, mo * sr - mr * so];
      const sum = Math.hypot(x, y) || 1;
      r[k] = r[m] = x / sum;
      o[k] = -y / sum; // the transform back is the same one over the other sign
      o[m] = y / sum;
    }
    fourier.run(r, o);
    let [delay, sum] = [0, 0];
    for (let i = 0; i < LATEST; i++) {
      sum += r[i] ** 2;
      if (Math.abs(r[i]) > Math.abs(r[delay])) delay = i;
    }
    return { delay, peak: Math.abs(r[delay]) / Math.sqrt(sum / LATEST) };
  }
}

const BANDS = [100, 300, 700, 1500, 3500, 7500].map((hz) => Math.round((hz * 1024) / RATE)); // rows of the spectrum where each one starts
const PAST = 1250; // hops, 20 seconds, that say how much of the song comes in
const OFTEN = 16; // hops between looks at that
const MARGIN = 10 ** 0.4; // times that the sound has to exceed the song to be someone singing

/** Tells the voice of the person from the song that comes in through speakers. In each band the microphone never has less than the song puts there, and that is the measure: with more than that, someone sings. */
export class Gate {
  private spectra = new Spectrum(1024);
  private samples = [new Float32Array(512), new Float32Array(512)];
  /** How much there is in each band of the microphone and of the song, for each hop from `first` on. */
  private seen: [number[], number[]][] = [];
  private first = 0;
  private share = BANDS.slice(1).map(() => 0);
  private looked = 0;

  /** Takes the same moments of both, at RATE. */
  take(mine: Float32Array, song: Float32Array) {
    this.samples = [join(this.samples[0], mine), join(this.samples[1], song)];
    let at = 0;
    for (; at + 1024 <= Math.min(this.samples[0].length, this.samples[1].length); at += HOP) {
      const [a, b] = this.samples.map((samples) => {
        const sizes = this.spectra.of(samples, at);
        return BANDS.slice(1).map((end, i) => sizes.subarray(BANDS[i], end).reduce((sum, x) => sum + x * x, 1e-9));
      });
      this.seen.push([a, b]);
    }
    this.samples = this.samples.map((samples) => samples.slice(at));
    const old = this.seen.length - PAST - 100;
    if (old > 0) {
      this.seen.splice(0, old);
      this.first += old;
    }
  }

  /** Whether someone sings at a hop, when the song takes `delay` seconds to come in. */
  sings(hop: number, delay: number): boolean {
    const late = Math.round((delay * RATE) / HOP);
    const at = hop - this.first;
    if (at - late < OFTEN || at >= this.seen.length) return true;
    if (hop - this.looked >= OFTEN) {
      this.looked = hop;
      this.share = this.share.map((_, band) => this.least(band, late));
    }
    let [heard, song] = [0, 0];
    this.share.forEach((share, band) => {
      heard += this.seen[at][0][band];
      const now = Math.max(...this.seen.slice(at - late - 3, at - late + 1).map((one) => one[1][band]));
      song += share * Math.max(now, this.mean(1, band, at - late, 16));
    });
    return heard > song * MARGIN;
  }

  /** How much of what the song has in a band comes in, seen in the moments when there is less of all the rest. */
  private least(band: number, late: number): number {
    const pairs: [number, number][] = [];
    for (let at = this.seen.length - 1; at - late >= 16; at -= 4) pairs.push([this.mean(0, band, at, 8), this.mean(1, band, at - late, 16)]);
    if (pairs.length < 15) return 0;
    const usual = pairs.map((pair) => pair[1]).sort((a, b) => a - b)[pairs.length >> 1];
    const shares = pairs.filter((pair) => pair[1] > usual * 0.1).map(([mine, song]) => mine / song).sort((a, b) => a - b);
    return shares[Math.floor(shares.length / 10)] ?? 0;
  }

  private mean(which: 0 | 1, band: number, at: number, hops: number) {
    let sum = 0;
    for (let i = at - hops + 1; i <= at; i++) sum += this.seen[Math.max(0, i)][which][band];
    return sum / hops;
  }
}

const FORGIVEN = 20; // seconds after it was last heard that the song is still expected in the microphone

/** Everything from the sound of the microphone to the notes. */
export class Hearing {
  private ear: Ear;
  private level = new Level();
  private echo = new Echo();
  private gate = new Gate();
  private down: [Resampler, Resampler];
  private slower = [new Resampler(RATE, SLOW), new Resampler(RATE, SLOW)];
  private count = 0;
  private delay: { seconds: number; hop: number } | null = null;

  constructor(rate: number, model: ArrayBuffer, code: ArrayBuffer) {
    this.ear = new Ear(model, code);
    this.down = [new Resampler(rate, RATE), new Resampler(rate, RATE)];
  }

  /** One note, or null, for each HOP / RATE seconds since the start. `echo` is whether the microphone hears what the page plays. */
  take(sound: Float32Array, played: Float32Array): { notes: (number | null)[]; echo: boolean } {
    const [mine, song] = [this.down[0].take(sound), this.down[1].take(played)];
    this.gate.take(mine, song);
    const seconds = this.echo.heard(this.slower[0].take(mine), this.slower[1].take(song), this.level.loud);
    if (seconds !== null) this.delay = { seconds, hop: this.count };
    else if (this.delay && this.count - this.delay.hop > (FORGIVEN * RATE) / HOP) this.delay = null;
    const { delay } = this;
    const notes = this.ear.hear(this.level.even(mine)).map(({ note, sure }) => {
      const hop = this.count++;
      return sure >= SURE && note >= LOWEST && note <= HIGHEST && (!delay || this.gate.sings(hop, delay.seconds)) ? note : null;
    });
    return { notes, echo: delay !== null };
  }
}

function loudness(samples: Float32Array) {
  let sum = 0;
  for (const x of samples) sum += x * x;
  return Math.sqrt(sum / (samples.length || 1));
}

function join(a: Float32Array, b: Float32Array) {
  const all = new Float32Array(a.length + b.length);
  all.set(a);
  all.set(b, a.length);
  return all;
}
