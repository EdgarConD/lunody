import type { Adding, Wanted } from "./adding";
import type { SongSummary, Task } from "./api";
import { shortTitle } from "./library";
import { progress } from "./lyrics";
import { plural, tr } from "./translate";

export type Kind = Task["kind"];
/** What the app is doing or will do: one line of the queue. */
export interface Item {
  id: string; kind: Kind; name: string; waits: boolean; says: string;
  /** The song, if it is already in the library. */
  song?: string;
  /** From 0 to 1, if it is known. */
  part?: number;
  /** What to cancel: a file that this page has not sent yet, something of the program, the lyrics of a song or, by its name, what is being sent now. */
  file?: Wanted; task?: string; lyrics?: string; sending?: string;
}

const LINK = /^https?:/i;
const LISTENING = { chords: "Buscando otra vez sus acordes", voice: "Escuchando las notas de la voz" } as const;
const WAITING = { chords: "Espera para buscar sus acordes", voice: "Espera su turno", lyrics: "Espera para poner su letra" } as const;

/** Without the ending of a file. A link stays whole. */
const bare = (name: string) => (LINK.test(name) ? name : name.replace(/\.\w{2,4}$/, ""));

/** The queue: first what is going on, then what waits. The files this page has not sent yet are only known here; the rest, in the program, and other devices see it too. */
export function queued(adding: Adding, tasks: Task[], songs: SongSummary[]): Item[] {
  const { now, waiting } = adding;
  const mine = now && tasks.find((task) => !task.song && task.asked === now.name);
  const items: Item[] = now && !mine ? [{ id: `now-${now.name}`, kind: "chords", name: bare(now.name), waits: false, says: tr(now.link ? "Descargando" : "Buscando sus acordes"), sending: now.name }] : [];
  for (const task of tasks) {
    const { id, kind, song } = task;
    const waits = task.status === "waiting";
    if (!song) {
      const says = tr(waits ? WAITING.chords : task.status === "working" ? "Buscando sus acordes" : LINK.test(task.asked ?? "") ? "Descargando" : "Copiando el archivo");
      items.push({ id: task === mine ? `now-${task.asked}` : id, kind, name: bare(task.name ?? ""), waits, says, task: id });
      continue;
    }
    const known = songs.find((one) => one.id === song);
    if (!known) continue; // deleted, or added a moment ago
    items.push({
      id, kind, song, name: shortTitle(known), waits, part: task.part || undefined,
      says: waits ? tr(WAITING[kind]) : kind === "lyrics" ? progress(task) : tr(LISTENING[kind]),
      ...(kind !== "lyrics" ? { task: id } : task.step !== "stopping" && { lyrics: song }),
    });
  }
  items.push(...waiting.map((file, i) => ({ id: `file-${i}-${file.name}`, kind: "chords" as const, name: bare(file.name), waits: true, says: tr("Espera para añadirse"), file })));
  return [...items.filter((one) => !one.waits), ...items.filter((one) => one.waits)];
}

export type State = "ready" | "none" | "working" | "failed";
export interface Part { kind: Kind; name: string; state: State; says: string }

/** What there is of a song, part by part, and what is missing. */
export function partsOf(song: SongSummary, tasks: Task[]): Part[] {
  const task = (kind: Kind) => tasks.find((one) => one.song === song.id && one.kind === kind);
  const chords = song.corrected ? plural(song.corrected, "Listos, con {n} corregido a mano", "Listos, con {n} corregidos a mano") : tr("Listos");
  const voice = song.voiceProblem ?? tr(song.voice === "ready" ? "Listas" : song.voice === "silent" ? "No se oye a nadie cantar" : song.voiceLater ? "Sin sacar. Se piden dentro de la canción" : "Se buscan al abrir la canción");
  const lyrics = tr(({
    heard: "La escribió la app", written: "La pusiste tú", silent: "No se oye letra", failed: "No se pudo escribir. Abre la canción para ver por qué", none: "Sin letra. Se obtiene dentro de la canción, en Opciones",
  } as const)[song.lyrics]);
  const state = (kind: Kind, now: string): State => (task(kind) ? "working" : now === "none" || now === "failed" ? now : "ready");
  return [
    { kind: "chords", name: tr("Acordes"), state: state("chords", "ready"), says: task("chords") ? tr((task("chords")?.status === "waiting" ? WAITING : LISTENING).chords) : chords },
    { kind: "voice", name: tr("Notas de la voz"), state: state("voice", song.voiceProblem ? "failed" : song.voice), says: task("voice") ? tr(task("voice")?.status === "waiting" ? WAITING.voice : "Buscándolas ahora") : voice },
    { kind: "lyrics", name: tr("Letra"), state: state("lyrics", song.lyrics), says: task("lyrics") ? tr("En proceso") : lyrics },
  ];
}

export const singsWords = (song: SongSummary) => song.lyrics === "heard" || song.lyrics === "written";
