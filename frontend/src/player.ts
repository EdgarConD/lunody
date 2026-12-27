import { refusal, soundUrl } from "./api";
import { catchUp, getOutput, wake, watchOutput } from "./sound";
import { Stretch, type Stereo } from "./stretch";

const BLOCK = 4; // seconds in each request
const LOADED_AHEAD = 60; // seconds; a pause in the wifi shorter than this is not heard
const LOADED_BEHIND = 20;
const QUEUED = 2; // seconds handed over early, so a busy page or one in the background does not cut the sound
const PIECE = 0.2; // seconds handed over at a time
const SOON = 0.06; // seconds from asking for a sound to its start
const TICK = 25; // milliseconds
const TRIES = 3;
const LIMIT = 15_000; // milliseconds for a request
const MOVED_LIMIT = 60_000; // moving a song to another key, or taking its voice out, takes a while the first time
const NOTICED = 300; // milliseconds of silence before saying that it waits
const NUDGE = 1000; // milliseconds between attempts to set the audio clock going again
const REVIVED = 3500; // milliseconds it may stand still before giving up

/**
 * A stretch without jumps, at one speed. Song second `from` sounds at second `at` of the audio clock, and what follows is handed over up to `until`, which is song second `reached`.
 * `speed` is in seconds of the song for each one of that clock. `frames` counts what was handed over; at 0 the first samples have not arrived and nothing sounds yet.
 */
interface Run { from: number; at: number; speed: number; until: number; reached: number; frames: number; out: GainNode; stretch: Stretch | null }

/**
 * Plays the recording by the clock of the audio output, the same one the chords use, so nothing can come between them. A media element has its own clock,
 * and once its sound passes through Web Audio, Safari on an iPad does not recover what it loses in a stall: the recording stays late until the next jump.
 * Here, when samples are missing, the clock of the song stops as well.
 */
export class Player {
  onPlaying: (playing: boolean) => void = () => undefined;
  onError: (why: string) => void = () => undefined;
  /** It should sound and it does not yet. */
  onWaiting: (waiting: boolean) => void = () => undefined;

  private run: Run | null = null;
  private rest = 0;
  private rate = 1;
  private timer = 0;
  private latency = 0;
  private waiting = false;
  /** Where the audio clock was, and when it last moved, when something last sounded and when it was last asked to go on, in milliseconds. */
  private clock = { at: 0, moved: 0, sounded: 0, nudged: 0 };
  private blocks = new Map<number, Int16Array | "coming">();
  private requests = new Set<AbortController>();
  private failures = 0;
  private why = ""; // what the program said the last time, if it answered
  private closed = false;
  private voice = true;

  constructor(private songId: string, readonly duration: number, private moved = 0) {
    this.load();
    document.addEventListener("visibilitychange", this.comeBack);
  }

  get paused() { return !this.run; }

  /** The second of the song that is heard now. */
  get currentTime() {
    if (!this.run) return this.rest;
    const { from, at, speed, reached } = this.run;
    return Math.min(reached, Math.max(from, from + (getOutput().context.currentTime - this.delay() - at) * speed));
  }

  /** The second of the song that was heard at one of the audio clock, or null if it did not sound. */
  secondAt(moment: number): number | null {
    if (!this.timing) return null;
    const { from, at, speed, reached } = this.timing;
    const second = from + (moment - this.delay() - at) * speed;
    return second >= from && second <= reached ? second : null;
  }

  set currentTime(to: number) {
    this.rest = Math.min(Math.max(0, to), this.duration);
    this.failures = 0;
    if (this.run) this.again(this.rest);
    else this.load();
  }

  set playbackRate(rate: number) {
    if (rate === this.rate) return;
    const here = this.currentTime;
    this.rate = rate;
    if (this.run) this.again(here);
  }

  /** How far to move the recording from its own key. The samples come already moved, and last the same, so nothing else changes. */
  set semitones(semitones: number) {
    if (semitones === this.moved) return;
    this.moved = semitones;
    this.change();
  }

  /** With the singer of the recording, or only with the band. */
  set withVoice(voice: boolean) {
    if (voice === this.voice) return;
    this.voice = voice;
    this.change();
  }

  /** The samples are others from now on. */
  private change() {
    const here = this.currentTime;
    this.forget();
    this.failures = 0;
    if (this.run) this.again(here);
    else this.load();
  }

  /** Go on from another place, or with other samples. */
  private again(from: number) {
    this.hush();
    catchUp();
    this.wake();
    this.start(from);
  }

  /** What is handed over to the output, to put something else on the same clock. It is another object after every jump or stall, and null while nothing sounds. */
  get timing(): Readonly<Pick<Run, "from" | "at" | "speed" | "reached">> | null {
    return this.run && this.run.frames && this.run.until > getOutput().context.currentTime ? this.run : null;
  }

  /** Call it from a click, because browsers only let sound start from one. */
  play() {
    if (this.run) return;
    catchUp();
    wake();
    this.failures = 0;
    this.start(this.rest >= this.duration - 0.05 ? 0 : this.rest);
    const now = performance.now();
    this.clock = { at: getOutput().context.currentTime, moved: now, sounded: now, nudged: now };
    this.timer = window.setInterval(() => {
      watchOutput();
      this.watch();
      this.fill();
    }, TICK);
    this.onPlaying(true);
  }

  pause() {
    if (!this.run) return;
    this.rest = this.currentTime;
    this.hush();
    this.run = null;
    clearInterval(this.timer);
    this.wait(false);
    this.onPlaying(false);
  }

  close() {
    this.pause();
    this.closed = true;
    this.forget();
    document.removeEventListener("visibilitychange", this.comeBack);
  }

  /** Let go of the samples, also of those on their way. */
  private forget() {
    this.blocks = new Map();
    for (const request of this.requests) request.abort();
    this.requests.clear();
  }

  /** An iPad stops the sound of a page that is not in view. */
  private comeBack = () => { if (this.run && document.visibilityState === "visible") this.wake(); };

  /** A device can stop the audio clock without being asked. Set it going again or, if it does not, pause, so that the page never says it plays in silence. */
  private watch() {
    const { clock, run } = this;
    const { currentTime, state } = getOutput().context;
    const now = performance.now();
    const hidden = document.visibilityState !== "visible";
    if (currentTime !== clock.at || hidden) {
      clock.at = currentTime;
      clock.moved = now;
      if (run?.frames || hidden) clock.sounded = now;
    } else if (now - clock.moved > REVIVED) return this.pause();
    // Right after it starts it can say that it runs and take a moment to move. Asking again then only holds it back.
    else if (now - Math.max(clock.nudged, state === "running" ? clock.moved : 0) > NUDGE) {
      this.wake();
    }
    this.wait(now - clock.sounded > NOTICED);
  }

  private wake() {
    this.clock.nudged = performance.now();
    wake();
  }

  private wait(waiting: boolean) {
    if (waiting === this.waiting) return;
    this.waiting = waiting;
    this.onWaiting(waiting);
  }

  /** Speakers without a cable sound late. Small changes are only noise in the measure. */
  private delay() {
    const { context } = getOutput();
    const now = (context.outputLatency || 0) + (context.baseLatency || 0); // older versions of Safari only know one of them
    if (Math.abs(now - this.latency) > 0.02) this.latency = now;
    return this.latency;
  }

  private hush() {
    if (!this.run) return;
    const { out } = this.run;
    out.gain.setTargetAtTime(0, getOutput().context.currentTime, 0.005);
    setTimeout(() => out.disconnect(), 100);
  }

  private start(from: number) {
    this.hush();
    const { context, rate, recording } = getOutput();
    const out = context.createGain();
    out.connect(recording);
    const stretch = this.rate === 1 ? null : new Stretch(from * rate, this.rate, rate, this.read);
    this.run = { from, at: Infinity, speed: (this.rate * context.sampleRate) / rate, until: 0, reached: from, frames: 0, out, stretch };
    this.fill();
  }

  private fill() {
    const run = this.run;
    if (!run) return;
    const { context, rate } = getOutput();
    const { sampleRate } = context;
    if (run.reached >= this.duration) {
      if (this.currentTime >= this.duration) this.pause();
      return;
    }
    if (run.frames && run.until < context.currentTime) return this.start(run.reached); // it ran out of samples
    while (run.until < context.currentTime + QUEUED && run.reached < this.duration) {
      const piece = run.stretch ? run.stretch.next() : this.read(Math.round(run.from * rate) + run.frames, Math.round(PIECE * rate));
      if (!piece) {
        if (run.frames || this.failures < TRIES) break;
        this.pause();
        return this.onError(this.why);
      }
      // Whole samples, so that the pieces join without a gap.
      if (!run.frames) run.at = run.until = Math.ceil((context.currentTime + SOON) * sampleRate) / sampleRate;
      const buffer = context.createBuffer(2, piece[0].length, sampleRate);
      piece.forEach((samples, side) => buffer.copyToChannel(samples as Float32Array<ArrayBuffer>, side));
      const source = context.createBufferSource();
      source.buffer = buffer;
      source.connect(run.out);
      source.start(run.until);
      run.frames += buffer.length;
      run.until = run.at + run.frames / sampleRate;
      run.reached = Math.min(this.duration, run.from + (run.until - run.at) * run.speed);
    }
    this.load();
  }

  /** Samples from a frame on, with silence before and after the song, or null if they have not arrived. */
  private read = (start: number, frames: number): Stereo | null => {
    const size = BLOCK * getOutput().rate;
    const out: Stereo = [new Float32Array(frames), new Float32Array(frames)];
    for (let index = Math.max(0, Math.floor(start / size)); index < Math.min(this.count, Math.ceil((start + frames) / size)); index++) {
      const block = this.blocks.get(index);
      if (!block || block === "coming") return null;
      const first = Math.max(start, index * size);
      const last = Math.min(start + frames, index * size + block.length / 2);
      for (let frame = first; frame < last; frame++) {
        const at = (frame - index * size) * 2;
        out[0][frame - start] = block[at] / 32768;
        out[1][frame - start] = block[at + 1] / 32768;
      }
    }
    return out;
  };

  private get count() { return Math.ceil(this.duration / BLOCK); }

  /** Ask for the nearest samples that are missing, two requests at a time, and let go of the ones far away. */
  private load() {
    if (this.closed || (!this.run && this.failures >= TRIES)) return;
    const here = this.run?.reached ?? this.rest;
    const first = Math.floor(Math.max(0, here - 0.1) / BLOCK);
    const last = Math.min(this.count, first + Math.ceil(LOADED_AHEAD / BLOCK));
    let coming = 0;
    for (const [index, block] of this.blocks) {
      if (block === "coming") coming++;
      else if (index < first - LOADED_BEHIND / BLOCK || index > last) this.blocks.delete(index);
    }
    for (let index = first; index < last && coming < 2; index++) {
      if (this.blocks.has(index)) continue;
      coming++;
      void this.fetch(index);
    }
  }

  private async fetch(index: number) {
    const { rate } = getOutput();
    const { blocks } = this;
    const request = new AbortController();
    const timeout = setTimeout(() => request.abort(), this.moved || !this.voice ? MOVED_LIMIT : LIMIT);
    this.requests.add(request);
    blocks.set(index, "coming");
    try {
      this.why = "";
      const response = await fetch(soundUrl(this.songId, rate, index * BLOCK * rate, BLOCK * rate, this.moved, this.voice), { signal: request.signal });
      if (!response.ok) throw await refusal(response).then(({ message }) => { this.why = message; });
      const samples = new Int16Array(await response.arrayBuffer());
      if (blocks !== this.blocks) return; // the key changed meanwhile
      blocks.set(index, samples);
      this.failures = 0;
    } catch {
      if (blocks !== this.blocks) return;
      await new Promise((done) => setTimeout(done, 1000));
      if (blocks !== this.blocks) return;
      blocks.delete(index);
      if (++this.failures === TRIES && !this.run && !this.closed) this.onError(this.why);
    } finally {
      clearTimeout(timeout);
      this.requests.delete(request);
    }
    if (this.run && !this.run.frames) this.fill();
    this.load();
  }
}
