import { lastAtOrBefore } from "./music";

/** Start and end in seconds of the recording, and the text with the space after it. Put together, the words of a line are the line. */
export type Word = [start: number, end: number, text: string];
export type Line = Word[];
export type Step = "queue" | "download" | "voice" | "letters" | "words" | "placing";
export interface Lyrics {
  /** `failed` can come with the lyrics there were before. */
  status: "none" | "working" | "ready" | "failed";
  step?: Step; part?: number; error?: string;
  source: "heard" | "written" | null; language: string | null; lines: Line[];
  /** Bytes to download before the app can write lyrics by itself, or place the ones it is given. */
  missing: { hear: number; place: number };
}

/** In the order they are offered: first the ones the app was tried with. */
export const LANGUAGES: [code: string, name: string][] = [
  ["es", "Español"], ["en", "Inglés"], ["ko", "Coreano"], ["zh", "Chino"], ["ja", "Japonés"], ["de", "Alemán"], ["ar", "Árabe"], ["yue", "Cantonés"], ["cs", "Checo"],
  ["da", "Danés"], ["fil", "Filipino"], ["fi", "Finés"], ["fr", "Francés"], ["el", "Griego"], ["hi", "Hindi"], ["hu", "Húngaro"], ["id", "Indonesio"], ["it", "Italiano"],
  ["mk", "Macedonio"], ["ms", "Malayo"], ["nl", "Neerlandés"], ["fa", "Persa"], ["pl", "Polaco"], ["pt", "Portugués"], ["ro", "Rumano"], ["ru", "Ruso"], ["sv", "Sueco"],
  ["th", "Tailandés"], ["tr", "Turco"], ["vi", "Vietnamita"],
];

const RESTS = 1.5; // seconds after a line before the next one takes its place, so there is time to read it
const ALMOST = 0.12; // seconds: a chord this close before a word belongs to it

const startOf = (line: Line) => line[0][0];
const endOf = (line: Line) => line[line.length - 1][1];

/** The line to show: the one that is sung or, in a long pause, the one that comes. */
export function lineAt(lines: Line[], time: number): number {
  const at = lastAtOrBefore(lines, time, startOf);
  return at + 1 < lines.length && time > endOf(lines[at]) + RESTS ? at + 1 : at;
}

/** The word that is sung, or -1. */
export function wordAt(line: Line, time: number): number {
  const at = lastAtOrBefore(line, time, (word) => word[0]);
  return line[at][0] <= time && time < line[at][1] ? at : -1;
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

/** How many letters wide a line is. Chinese, Japanese and Korean signs take the room of two. */
export const widthOf = (line: Line) => line.reduce((sum, word) => sum + word[2].length + (word[2].match(/[\u1100-\u11ff\u2e80-\ud7ff\uf900-\ufaff\uff00-\uff60]/g)?.length ?? 0), 0);

export function sizeOf(bytes: number): string {
  return bytes >= 1e9 ? `${(bytes / 1e9).toFixed(1)} GB` : `${Math.max(1, Math.round(bytes / 1e6))} MB`;
}

export function progress({ step, part = 0, missing }: Lyrics): string {
  const done = `${Math.round(part * 100)} %`;
  switch (step) {
    case "download": return `Descargando lo que hace falta para la letra: ${done}. Solo pasa una vez, y mientras puedes usar la app.`;
    case "voice": return "Separando la voz de la música…";
    case "letters": return `Escuchando la voz: ${done}`;
    case "words": return `Escribiendo la letra: ${done}`;
    case "placing": return "Buscando cuándo se canta cada palabra…";
    default: return missing.hear ? "Preparando la descarga…" : "Esperando a que termine la letra de otra canción…";
  }
}
