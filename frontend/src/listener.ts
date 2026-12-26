/** Hears the microphone apart from the page, so that neither has to wait for the other. */
import { Hearing } from "./hearing";
import { HOP, RATE } from "./pitch";
import type { Piece } from "./tap";

export interface Start { rate: number; model: ArrayBuffer; code: ArrayBuffer; tap: MessagePort }
/** The notes that follow one another every `every` seconds, the first one at second `from` of the audio clock. */
export interface Told { from: number; every: number; notes: (number | null)[]; echo: boolean }

self.onmessage = ({ data: { rate, model, code, tap } }: MessageEvent<Start>) => {
  const hearing = new Hearing(rate, model, code);
  let begin: number | null = null;
  let count = 0;
  tap.onmessage = ({ data: { at, mine, song } }: MessageEvent<Piece>) => {
    begin ??= at;
    const { notes, echo } = hearing.take(mine, song);
    if (notes.length) postMessage({ from: begin + (count * HOP) / RATE, every: HOP / RATE, notes, echo } satisfies Told);
    count += notes.length;
  };
};
