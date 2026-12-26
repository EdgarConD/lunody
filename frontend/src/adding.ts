import { addLink, addSong, Unreachable, type SongSummary } from "./api";
import type { Song } from "./music";

/** Something to add: a file, or a link to one. */
export interface Wanted { name: string; link?: string; file?: File; send: () => Promise<Song> }
export interface Refused { name: string; reason: string; link?: string }
export interface Adding {
  /** The one being added now, or null when nothing is. */
  now: Wanted | null;
  /** How many of this batch are finished, well or badly, and how many it has. */
  done: number; total: number;
  added: Song[]; refused: Refused[];
  /** Files left out because their songs were already here. */
  known: number;
  /** Why the whole batch stopped, if it did. */
  halted: string;
}

const MEDIA = /\.(mp3|m4a|m4b|aac|wav|flac|ogg|oga|opus|wma|aiff?|caf|ape|wv|amr|mp4|m4v|mov|mkv|webm|avi|wmv|mpe?g|flv|3gp|ts|mts)$/i;
const NOTHING: Adding = { now: null, done: 0, total: 0, added: [], refused: [], known: 0, halted: "" };

/** Adds songs one after another, because each one takes all the processor. It belongs to the page and not to the home screen, so it goes on while a song is open. */
export class Queue {
  state = NOTHING;
  private waiting: Wanted[] = [];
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
    this.waiting.push(...wanted);
    this.set({ ...(busy ? {} : NOTHING), known: (busy ? this.state.known : 0) + known, total: (busy ? this.state.total : 0) + wanted.length });
    if (!busy) void this.run();
  }

  /** What is being added or waits for its turn. */
  pending = () => coming([...(this.state.now ? [this.state.now] : []), ...this.waiting]);

  /** Leaves out the ones that have not started. */
  stop = () => {
    this.set({ total: this.state.total - this.waiting.length });
    this.waiting = [];
  };

  /** Forgets how the last batch went, once the person has seen it. */
  clear = () => { if (!this.state.now) this.set(NOTHING); };

  private async run() {
    for (let now = this.waiting.shift(); now; now = this.waiting.shift()) {
      this.set({ now });
      try {
        const song = await now.send();
        this.set({ added: [...this.state.added, song] });
      } catch (reason) {
        const { message } = reason as Error;
        if (reason instanceof Unreachable && this.waiting.length) { // the rest would fail the same way
          this.set({ halted: `${message} Quedaron ${this.waiting.length + 1} sin añadir.` });
          this.waiting = [];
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

export const fromFile = (file: File): Wanted => ({ name: file.name, file, send: () => addSong(file) });
export const fromLink = (link: string): Wanted => ({ name: link, link, send: () => addLink(link) });

/** The links in a text, one per line or with spaces between them, each one once. */
export const linksIn = (text: string) => [...new Set(text.split(/\s+/).filter(Boolean))];

type Origin = Pick<SongSummary, "file" | "size">;
const byPath = new Intl.Collator("es", { numeric: true }).compare;
const stem = (name: string) => name.replace(/\.[^.]*$/, "").normalize().slice(0, 200);
/** The files that are on their way, as the songs they will be. */
const coming = (wanted: Wanted[]): Origin[] => wanted.flatMap(({ file }) => (file ? { file: stem(file.name), size: file.size } : []));

/** The songs among many files, in the order of their names, without the ones that are already here. A single file is always let through: the person means it, and the program says what is wrong with it. */
export function choose(files: File[], songs: Origin[]): { fresh: File[]; known: number } {
  if (files.length === 1) return { fresh: files, known: 0 };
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
