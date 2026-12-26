/** Runs where the sound is made, and hands over what comes in through the microphone and what the page plays at the same time. */
declare const registerProcessor: (name: string, kind: unknown) => void;
declare const currentTime: number;
declare class AudioWorkletProcessor { port: MessagePort }

export const PIECE = 768; // samples handed over at once

/** `at` is the second of the audio clock of the first sample. */
export interface Piece { at: number; mine: Float32Array; song: Float32Array }

class Tap extends AudioWorkletProcessor {
  private to: MessagePort | null = null;
  private open = true;
  private piece = this.empty(0);
  private filled = 0;

  constructor() {
    super();
    // First where to hand it over, and in the end nothing, to be let go.
    this.port.onmessage = ({ data }) => {
      this.to = data;
      this.open = data !== null;
    };
  }

  process([mine, song]: Float32Array[][]) {
    const length = 128;
    if (!this.filled) this.piece = this.empty(currentTime);
    // A microphone in stereo can have the voice in one side only, so they are added up.
    for (const channel of mine) for (let i = 0; i < length; i++) this.piece.mine[this.filled + i] += channel[i];
    for (const channel of song) for (let i = 0; i < length; i++) this.piece.song[this.filled + i] += channel[i];
    this.filled += length;
    if (this.filled === PIECE) {
      this.to?.postMessage(this.piece, [this.piece.mine.buffer, this.piece.song.buffer]);
      this.filled = 0;
    }
    return this.open;
  }

  private empty(at: number) { return { at, mine: new Float32Array(PIECE), song: new Float32Array(PIECE) }; }
}

registerProcessor("tap", Tap);
