import type { Adding, Wanted } from "./adding";
import type { SongSummary, Task } from "./api";
import { shortTitle } from "./library";
import { progress } from "./lyrics";

export type Kind = Task["kind"];
/** What the app is doing or will do: one line of the queue. */
export interface Item {
  id: string; kind: Kind; name: string; waits: boolean; says: string;
  /** The song, if it is already in the library. */
  song?: string;
  /** From 0 to 1, if it is known. */
  part?: number;
  /** What to take out of the queue, for the ones that allow it. */
  file?: Wanted; task?: string; lyrics?: string;
}

const LINK = /^https?:/i;
const LISTENING = { chords: "Buscando otra vez sus acordes", voice: "Escuchando las notas de la voz", lyrics: "" };
const WAITING = { chords: "Espera para buscar sus acordes", voice: "", lyrics: "Espera para poner su letra" };

/** Without the ending of a file. A link stays whole. */
const bare = (name: string) => (LINK.test(name) ? name : name.replace(/\.\w{2,4}$/, ""));

/** The queue: first what is going on, then what waits. The files this page has not sent yet are only known here; the rest, in the program, and other devices see it too. */
export function queued(adding: Adding, tasks: Task[], songs: SongSummary[]): Item[] {
  const { now, waiting } = adding;
  const mine = now && tasks.find((task) => !task.song && task.asked === now.name);
  const items: Item[] = now && !mine ? [{ id: "now", kind: "chords", name: bare(now.name), waits: false, says: now.link ? "Descargando" : "Buscando sus acordes" }] : [];
  for (const task of tasks) {
    const { id, kind, song } = task;
    const waits = task.status === "waiting";
    if (!song) {
      const says = waits ? WAITING.chords : task.status === "working" ? "Buscando sus acordes" : LINK.test(task.asked ?? "") ? "Descargando" : "Copiando el archivo";
      items.push({ id: task === mine ? "now" : id, kind, name: bare(task.name ?? ""), waits, says, ...(waits && { task: id }) });
      continue;
    }
    const known = songs.find((one) => one.id === song);
    if (!known) continue; // deleted, or added a moment ago
    items.push({
      id, kind, song, name: shortTitle(known), waits, part: task.part || undefined,
      says: waits ? WAITING[kind] : kind === "lyrics" ? progress(task) : LISTENING[kind],
      ...(kind === "lyrics" ? task.step !== "stopping" && { lyrics: song } : waits && { task: id }),
    });
  }
  items.push(...waiting.map((file, i) => ({ id: `file-${i}-${file.name}`, kind: "chords" as const, name: bare(file.name), waits: true, says: "Espera para añadirse", file })));
  return [...items.filter((one) => !one.waits), ...items.filter((one) => one.waits)];
}

export type State = "ready" | "none" | "working" | "failed";
export interface Part { kind: Kind; name: string; state: State; says: string }

/** What there is of a song, part by part, and what is missing. */
export function partsOf(song: SongSummary, tasks: Task[]): Part[] {
  const task = (kind: Kind) => tasks.find((one) => one.song === song.id && one.kind === kind);
  const chords = song.corrected ? `Listos, con ${song.corrected === 1 ? "1 corregido" : `${song.corrected} corregidos`} a mano` : "Listos";
  const voice = { ready: "Listas", silent: "No se oye a nadie cantar", none: song.voiceLater ? "Sin sacar. Se piden dentro de la canción" : "Se buscan al abrir la canción" }[song.voice];
  const lyrics = {
    heard: "La escribió la app", written: "La pusiste tú", silent: "No se oye letra", failed: "No se pudo escribir. Abre la canción para ver por qué", none: "Sin letra. Se obtiene dentro de la canción, en Opciones",
  }[song.lyrics];
  const state = (kind: Kind, now: string): State => (task(kind) ? "working" : now === "none" || now === "failed" ? now : "ready");
  return [
    { kind: "chords", name: "Acordes", state: state("chords", "ready"), says: task("chords") ? (task("chords")?.status === "waiting" ? WAITING : LISTENING).chords : chords },
    { kind: "voice", name: "Notas de la voz", state: state("voice", song.voice), says: task("voice") ? "Buscándolas ahora" : voice },
    { kind: "lyrics", name: "Letra", state: state("lyrics", song.lyrics), says: task("lyrics") ? "En proceso" : lyrics },
  ];
}

export const singsWords = (song: SongSummary) => song.lyrics === "heard" || song.lyrics === "written";
