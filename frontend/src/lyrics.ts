import { lastAtOrBefore, type Bar } from "./music";
import { tr, type Text } from "./translate";

/** Start and end in seconds of the recording, and the text with the space after it. Put together, the words of a line are the line. */
export type Word = [start: number, end: number, text: string];
export type Line = Word[];
export type Step = "queue" | "download" | "voice" | "letters" | "words" | "placing" | "stopping";
export interface Lyrics {
  /** `failed` can come with the lyrics there were before. */
  status: "none" | "working" | "ready" | "failed";
  step?: Step; part?: number; error?: string;
  /** Bytes of the download that is going on. */
  size?: number;
  source: "heard" | "written" | null; language: string | null; lines: Line[];
  /** The model that finds the moment of each word is always needed; the other one, only for the app to write the lyrics. In bytes. */
  models: { placer: Model; writer: Model };
}
export interface Model { size: number; missing: number }

/** The languages of the songs: first the ones the app was tried with, and the rest by name. */
export const TRIED = 5;
export const LANGUAGES: [code: string, name: Text][] = [
  ["es", "Español"], ["en", "Inglés"], ["ko", "Coreano"], ["zh", "Chino"], ["ja", "Japonés"], ["de", "Alemán"], ["ar", "Árabe"], ["yue", "Cantonés"], ["cs", "Checo"],
  ["da", "Danés"], ["fil", "Filipino"], ["fi", "Finés"], ["fr", "Francés"], ["el", "Griego"], ["hi", "Hindi"], ["hu", "Húngaro"], ["id", "Indonesio"], ["it", "Italiano"],
  ["mk", "Macedonio"], ["ms", "Malayo"], ["nl", "Neerlandés"], ["fa", "Persa"], ["pl", "Polaco"], ["pt", "Portugués"], ["ro", "Rumano"], ["ru", "Ruso"], ["sv", "Sueco"],
  ["th", "Tailandés"], ["tr", "Turco"], ["vi", "Vietnamita"],
];

const RESTS = 1.5; // seconds after a line before the next one takes its place, so there is time to read it
const INSTRUMENTAL = 5; // seconds without voice that make an instrumental part
export const COUNT = 4; // beats before the voice that are counted
const ALMOST = 0.12; // seconds: a chord this close before a word belongs to it

const startOf = (line: Line) => line[0][0];
const endOf = (line: Line) => line[line.length - 1][1];

/** The line to show: the one that is sung or, some seconds after it, the one that comes. */
export function lineAt(lines: Line[], time: number, rests = RESTS): number {
  const at = lastAtOrBefore(lines, time, startOf);
  return at + 1 < lines.length && time > endOf(lines[at]) + rests ? at + 1 : at;
}

/** In an instrumental part, the second when the voice comes back, or Infinity if it does not. */
export function voiceAfter(lines: Line[], time: number, duration: number): number | null {
  const at = lastAtOrBefore(lines, time, startOf);
  const before = startOf(lines[at]) <= time;
  const from = before ? endOf(lines[at]) + RESTS : 0;
  const next = before ? lines[at + 1] : lines[0];
  const to = next ? startOf(next) : Infinity;
  return time >= from && time < to && Math.min(to, duration) - from >= INSTRUMENTAL - RESTS ? to : null;
}

/** How many of the last beats before the voice have sounded, or -1 while it is not time to count. */
export function counted(beats: number[], voice: number, time: number): number {
  if (voice === Infinity) return -1;
  const enters = lastAtOrBefore(beats, voice + ALMOST, (beat) => beat);
  const sounded = lastAtOrBefore(beats, time + 0.02, (beat) => beat) - (enters - COUNT);
  return time < beats[0] || sounded < 0 ? -1 : Math.min(sounded + 1, COUNT);
}

/** How high each bar of the wave is, from 0 to 1. It goes with the beat, so it also stops and slows down with the song. */
export function wave(beats: number[], time: number): number[] {
  const at = lastAtOrBefore(beats, time, (beat) => beat);
  const length = (beats[at + 1] ?? beats[at] + 0.5) - beats[at];
  const phase = (at + Math.max(0, Math.min(1, (time - beats[at]) / length))) / 2;
  return Array.from({ length: COUNT }, (_, i) => 0.5 + 0.5 * Math.cos(2 * Math.PI * (phase - i / COUNT)));
}

/** The word that is sung, or -1. */
export function wordAt(line: Line, time: number): number {
  const at = lastAtOrBefore(line, time, (word) => word[0]);
  return line[at][0] <= time && time < line[at][1] ? at : -1;
}

/** The words that are sung in each bar, and how far into it the first one comes, from 0 to 1. */
export function wordsUnder(bars: Bar[], beats: number[], lines: Line[]): { from: number; words: Word[] }[] {
  const out = bars.map(() => ({ from: 0, words: [] as Word[] }));
  // Two lines can share a bar, and the last word of a line has no space after it.
  for (const word of lines.flatMap((line) => line.map(([start, end, text], i): Word => [start, end, i === line.length - 1 ? `${text.trimEnd()} ` : text]))) {
    const beat = lastAtOrBefore(beats, word[0] + ALMOST, (b) => b);
    const at = lastAtOrBefore(bars, beat, (bar) => bar.first);
    if (!out[at]) continue;
    const { first, last } = bars[at];
    if (!out[at].words.length) out[at].from = Math.max(0, (beat - first) / (last - first));
    out[at].words.push(word);
  }
  return out;
}

/** Where to write each text so that it starts when it sounds, or right after the one before if that leaves no room. In rem: `pace` for a second and `letter` for a letter. */
export function apart(texts: { start: number; text: string }[], pace: number, letter: number): { start: number; text: string; left: number }[] {
  let free = -Infinity;
  return texts.map(({ start, text }) => {
    const left = Math.max(start * pace, free);
    free = left + (text.length + (text.match(WIDE)?.length ?? 0) + 0.8) * letter;
    return { start, text, left };
  });
}

export interface Change { start: number; name: string }

/** The chords to write over each word of a line, and the ones that come after the last word. The first word always has the chord that sounds there. */
export function chordsOver(line: Line, until: number, changes: Change[]): { over: string[][]; after: string[] } {
  const over: string[][] = line.map(() => []);
  const after: string[] = [];
  if (!changes.length) return { over, after };
  const first = lastAtOrBefore(changes, startOf(line) + ALMOST, (c) => c.start);
  for (let i = first; i < changes.length && (i === first || changes[i].start < until - ALMOST); i++) {
    const { start, name } = changes[i];
    if (start >= endOf(line)) after.push(name);
    else over[i === first ? 0 : lastAtOrBefore(line, start + ALMOST, (word) => word[0])].push(name);
  }
  return { over, after };
}

export const textOf = (lines: Line[]) => lines.map((line) => line.map((word) => word[2]).join("").trimEnd()).join("\n");

const WIDE = /[\u1100-\u11ff\u2e80-\ud7ff\uf900-\ufaff\uff00-\uff60]/g;
/** How many letters wide a line is. Chinese, Japanese and Korean signs take the room of two. */
export const widthOf = (line: Line) => line.reduce((sum, word) => sum + word[2].length + (word[2].match(WIDE)?.length ?? 0), 0);

export function sizeOf(bytes: number): string {
  return bytes >= 1e9 ? `${(bytes / 1e9).toFixed(1)} GB` : `${Math.max(1, Math.round(bytes / 1e6))} MB`;
}

/** What a way of having lyrics takes from the disk. */
export function room(...models: Model[]): string {
  const size = models.reduce((sum, model) => sum + model.size, 0);
  const missing = models.reduce((sum, model) => sum + model.missing, 0);
  if (!missing) return tr("{size}, ya descargados", { size: sizeOf(size) });
  return tr(missing < size ? "{size}: faltan {missing} por descargar" : "{size}, se descargan una sola vez", { size: sizeOf(size), missing: sizeOf(missing) });
}

export function progress({ step, part = 0, size = 0 }: Pick<Lyrics, "step" | "part" | "size">): string {
  const done = tr("{n} %", { n: Math.round(part * 100) });
  switch (step) {
    case "download": return tr("Descargando {size}: {done}. Solo pasa una vez, y mientras puedes usar la app.", { size: sizeOf(size), done });
    case "voice": return tr("Separando la voz de la música…");
    case "letters": return tr("Escuchando la voz: {done}", { done });
    case "words": return tr("Escribiendo la letra: {done}", { done });
    case "placing": return tr("Buscando cuándo se canta cada palabra…");
    case "stopping": return tr("Deteniendo…");
    default: return tr("Esperando a que termine la letra de otra canción…");
  }
}
