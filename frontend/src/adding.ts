import { addLink, addSong, askForMelody, Conflict, Full, hearLyrics, Unreachable, type SongSummary } from "./api";
import type { Song } from "./music";
import { joined, tongue, tr } from "./translate";

/** Something to add: a file, or a link to one. */
export interface Wanted { name: string; link?: string; file?: File; send: (stop: AbortSignal) => Promise<Song> }
export interface Refused { name: string; reason: string; link?: string }
export interface Adding {
  /** The one being added now, or null when nothing is. */
  now: Wanted | null;
  /** The ones that come after it. */
  waiting: Wanted[];
  /** How many of this batch are finished, well or badly, and how many it has. */
  done: number; total: number;
  added: Song[]; refused: Refused[];
  /** Files left out because their songs were already here. */
  known: number;
  /** Why the whole batch stopped, if it did. */
  halted: string;
}

const MEDIA = /\.(mp3|m4a|m4b|aac|wav|flac|ogg|oga|opus|wma|aiff?|caf|ape|wv|amr|mp4|m4v|mov|mkv|webm|avi|wmv|mpe?g|flv|3gp|ts|mts)$/i;
const NOTHING: Adding = { now: null, waiting: [], done: 0, total: 0, added: [], refused: [], known: 0, halted: "" };

/** Adds songs one after another, because each one takes all the processor. It belongs to the page and not to the home screen, so it goes on while a song is open. */
export class Queue {
  state = NOTHING;
  private stopping = new AbortController();
  private listeners = new Set<() => void>();

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  };
  read = () => this.state;

  private set(change: Partial<Adding>) {
    this.state = { ...this.state, ...change };
    this.listeners.forEach((listener) => listener());
  }

  /** While others are being added, these join them. */
  add(wanted: Wanted[], known = 0) {
    const busy = this.state.now !== null;
    this.set({ ...(busy ? {} : NOTHING), waiting: [...this.state.waiting, ...wanted], known: (busy ? this.state.known : 0) + known, total: (busy ? this.state.total : 0) + wanted.length });
    if (!busy) void this.run();
  }

  /** What is being added or waits for its turn. */
  pending = () => coming([...(this.state.now ? [this.state.now] : []), ...this.state.waiting]);

  /** Leaves out the ones that have not started. */
  stop = () => this.set({ total: this.state.total - this.state.waiting.length, waiting: [] });

  /** Leaves out one that has not started. */
  remove = (one: Wanted) => {
    const waiting = this.state.waiting.filter((other) => other !== one);
    this.set({ waiting, total: this.state.total - this.state.waiting.length + waiting.length });
  };

  /** Stops sending the one that is being added. What the program already has goes on there until it is cancelled too. */
  cancel = () => this.stopping.abort();

  /** Forgets how the last batch went, once the person has seen it. */
  clear = () => { if (!this.state.now) this.set(NOTHING); };

  private async run() {
    while (this.state.waiting.length) {
      const [now, ...waiting] = this.state.waiting;
      this.set({ now, waiting });
      const { signal } = this.stopping = new AbortController();
      try {
        const song = await now.send(signal);
        this.set({ added: [...this.state.added, song] });
      } catch (reason) {
        const { message } = reason as Error;
        if (reason instanceof Conflict || signal.aborted) { // the person cancelled it
          this.set({ total: this.state.total - 1 });
          continue;
        }
        if ((reason instanceof Unreachable || reason instanceof Full) && this.state.waiting.length) { // the rest would fail the same way
          this.set({ halted: joined(message, tr("Quedaron {n} sin añadir.", { n: this.state.waiting.length + 1 })), waiting: [] });
        } else this.set({ refused: [...this.state.refused, { name: now.name, link: now.link, reason: message }] });
      }
      this.set({ done: this.state.done + 1 });
    }
    this.set({ now: null });
  }
}

export const queue = new Queue();
// Closing the page would lose the ones that are waiting.
if (typeof window !== "undefined") window.addEventListener("beforeunload", (event) => { if (queue.state.now) event.preventDefault(); });

/** What the person wants of a new song besides its chords, which everything else needs. */
export interface Wants { voice: boolean; lyrics: boolean }

/** The answer to give without asking, or to propose. Kept on each device. */
export function savedWants(): { wants: Wants; always: boolean } {
  try {
    const { voice = true, lyrics = false, always = false } = JSON.parse(localStorage.getItem("wants") ?? "{}") ?? {};
    return { wants: { voice: Boolean(voice), lyrics: Boolean(lyrics) }, always: Boolean(always) };
  } catch {
    return { wants: { voice: true, lyrics: false }, always: false };
  }
}

export function saveWants(wants: Wants, always: boolean) {
  try { localStorage.setItem("wants", JSON.stringify({ ...wants, always })); } catch { /* private browsing: not remembered */ }
}

/** Asks for the rest without waiting for it. The program has its own line, and what fails can be asked for again inside the song, where it says why. */
const andMore = ({ voice, lyrics }: Wants) => (song: Song): Song => {
  if (voice) askForMelody(song.id).catch(() => undefined);
  if (lyrics) hearLyrics(song.id, null).catch(() => undefined);
  return song;
};

export const fromFile = (wants: Wants) => (file: File): Wanted => ({ name: file.name, file, send: (stop) => addSong(file, wants.voice, stop).then(andMore(wants)) });
export const fromLink = (wants: Wants) => (link: string): Wanted => ({ name: link, link, send: (stop) => addLink(link, wants.voice, stop).then(andMore(wants)) });

/** The links in a text, one per line or with spaces between them, each one once. */
export const linksIn = (text: string) => [...new Set(text.split(/\s+/).filter(Boolean))];

type Origin = Pick<SongSummary, "file" | "size">;
const stem = (name: string) => name.replace(/\.[^.]*$/, "").normalize().slice(0, 200);
/** The files that are on their way, as the songs they will be. */
const coming = (wanted: Wanted[]): Origin[] => wanted.flatMap(({ file }) => (file ? { file: stem(file.name), size: file.size } : []));

/** The songs among many files, in the order of their names, without the ones that are already here. A single file is always let through: the person means it, and the program says what is wrong with it. */
export function choose(files: File[], songs: Origin[]): { fresh: File[]; known: number } {
  if (files.length === 1) return { fresh: files, known: 0 };
  const { compare: byPath } = new Intl.Collator(tongue(), { numeric: true });
  const media = files.filter((f) => !f.name.startsWith(".") && (MEDIA.test(f.name) || /^(audio|video)\//.test(f.type)))
    .sort((a, b) => byPath(a.webkitRelativePath || a.name, b.webkitRelativePath || b.name));
  // Songs from before version 0.18 did not keep the size of their file.
  const fresh = media.filter((f) => !songs.some((s) => s.file.normalize() === stem(f.name) && (s.size ?? f.size) === f.size));
  return { fresh, known: media.length - fresh.length };
}

function contents(entry: FileSystemEntry): Promise<File[]> {
  if (entry.isFile) return new Promise((resolve) => (entry as FileSystemFileEntry).file((file) => resolve([file]), () => resolve([])));
  const reader = (entry as FileSystemDirectoryEntry).createReader();
  const next = () => new Promise<FileSystemEntry[]>((resolve) => reader.readEntries(resolve, () => resolve([])));
  return (async () => {
    const found: File[] = [];
    for (let some = await next(); some.length; some = await next()) { // browsers give a hundred at a time
      for (const inside of some) found.push(...await contents(inside));
    }
    return found;
  })();
}

/** What was dropped on the page, with what is inside the folders. */
export function dropped(data: DataTransfer): Promise<File[]> {
  const entries = [...data.items].flatMap((item) => item.webkitGetAsEntry?.() ?? []); // now, because later the browser has emptied it
  const files = [...data.files];
  return entries.length ? Promise.all(entries.map(contents)).then((all) => all.flat()) : Promise.resolve(files);
}
