/** The Fourier transform of a power of two of samples, over the same numbers. */
export class Fourier {
  private turns: Float64Array;
  private order: Uint16Array;
  readonly size: number;

  constructor(size: number) {
    this.size = size;
    this.turns = Float64Array.from({ length: size }, (_, i) => (i % 2 ? -Math.sin((Math.PI * (i - 1)) / size) : Math.cos((Math.PI * i) / size)));
    this.order = new Uint16Array(size);
    for (let i = 1; i < size; i++) this.order[i] = (this.order[i >> 1] >> 1) | (i & 1 ? size >> 1 : 0);
  }

  run(real: Float64Array, other: Float64Array) {
    const { size, turns, order } = this;
    for (let i = 0; i < size; i++) {
      const j = order[i];
      if (j <= i) continue;
      const [r, o] = [real[i], other[i]];
      real[i] = real[j];
      other[i] = other[j];
      real[j] = r;
      other[j] = o;
    }
    for (let half = 1; half < size; half *= 2) {
      const step = size / half;
      for (let k = 0; k < half; k++) {
        const cos = turns[k * step];
        const sin = turns[k * step + 1];
        for (let a = k; a < size; a += 2 * half) {
          const b = a + half;
          const r = real[b] * cos - other[b] * sin;
          const o = real[b] * sin + other[b] * cos;
          real[b] = real[a] - r;
          other[b] = other[a] - o;
          real[a] += r;
          other[a] += o;
        }
      }
    }
  }
}

/** The size of each frequency in a window of samples. */
export class Spectrum {
  private fourier: Fourier;
  private window: Float32Array;
  private real: Float64Array;
  private other: Float64Array;
  private sizes: Float64Array;

  constructor(size: number) {
    this.fourier = new Fourier(size);
    this.window = Float32Array.from({ length: size }, (_, i) => Math.sin((Math.PI * i) / size) ** 2);
    [this.real, this.other, this.sizes] = [new Float64Array(size), new Float64Array(size), new Float64Array(size / 2 + 1)];
  }

  /** Where there are no samples there is silence. */
  of(samples: Float32Array, start: number): Float64Array {
    const { fourier, window, real, other, sizes } = this;
    for (let i = 0; i < window.length; i++) real[i] = (samples[start + i] ?? 0) * window[i];
    other.fill(0);
    fourier.run(real, other);
    for (let i = 0; i < sizes.length; i++) sizes[i] = Math.sqrt(real[i] ** 2 + other[i] ** 2);
    return sizes;
  }
}
