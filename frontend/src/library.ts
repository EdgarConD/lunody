import type { SongSummary } from "./api";
import { keyName } from "./music";
import { tongue } from "./translate";

/** The ways to order the library, as the menu shows them. */
export const ORDERS = { recent: "Añadidas hace poco", title: "Título", artist: "Artista", key: "Tonalidad", tempo: "Tempo", duration: "Duración" } as const;
export type Order = keyof typeof ORDERS;
/** The columns of the list. Touching the name of one puts the songs in its order. */
export const COLUMNS: Order[] = ["title", "artist", "key", "tempo", "duration"];

/** The ways to see the library. */
export const VIEWS = { cards: "Tarjetas", rows: "Lista" } as const;
export type View = keyof typeof VIEWS;

/** A choice kept on each device, or the usual one if there is none. */
export function savedChoice<T extends string>(name: string, choices: Record<T, string>, usual: T): T {
  try {
    const found = localStorage.getItem(name);
    return found && Object.hasOwn(choices, found) ? found as T : usual;
  } catch {
    return usual;
  }
}

export function saveChoice(name: string, choice: string) {
  try { localStorage.setItem(name, choice); } catch { /* private browsing: not remembered */ }
}

export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

const letters = () => new Intl.Collator(tongue(), { numeric: true, sensitivity: "base", ignorePunctuation: true });
const plain = (text: string) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

/** File names often carry the artist, as in "Imagine - John Lennon". The card already says it apart, so it is not repeated. */
export function shortTitle({ title, artist }: Pick<SongSummary, "title" | "artist">): string {
  if (!artist) return title;
  const [whole, name] = [title.toLowerCase(), artist.toLowerCase()];
  if (whole.length !== title.length || name.length !== artist.length) return title;
  const before = whole.startsWith(name) && title.slice(artist.length).match(/^\s+[-–—|]\s+(?=\S)/);
  if (before) return title.slice(artist.length + before[0].length);
  const after = whole.endsWith(name) && title.slice(0, -artist.length).match(/^(.*\S)\s+[-–—|]\s+$/s);
  return after ? after[1] : title;
}

/** Every word has to be somewhere in the title, the artist or the key. Accents and capitals do not count. */
export function matches(song: SongSummary, search: string): boolean {
  const text = plain(`${song.title} ${song.artist} ${keyName(song.key)}`);
  return plain(search).split(/\s+/).every((word) => text.includes(word));
}

/** The songs arrive with the last one added first, and that order settles the ties. */
export function ordered(songs: SongSummary[], order: Order): SongSummary[] {
  const { compare: inOrder } = letters();
  const byTitle = (a: SongSummary, b: SongSummary) => inOrder(shortTitle(a), shortTitle(b));
  const compare: Record<Order, (a: SongSummary, b: SongSummary) => number> = {
    recent: () => 0,
    title: byTitle,
    artist: (a, b) => Number(!a.artist) - Number(!b.artist) || inOrder(a.artist, b.artist) || byTitle(a, b),
    key: (a, b) => a.key.tonic - b.key.tonic || a.key.mode.localeCompare(b.key.mode) || byTitle(a, b),
    tempo: (a, b) => a.tempo - b.tempo || byTitle(a, b),
    duration: (a, b) => a.duration - b.duration || byTitle(a, b),
  };
  return [...songs].sort(compare[order]);
}

/** The stretches where the root of the chord stays the same: where each one starts, how long it lasts and how high it goes. */
export function steps(shape: (number | null)[]): { at: number; long: number; root: number }[] {
  const out: { at: number; long: number; root: number }[] = [];
  shape.forEach((root, at) => {
    const last = out[out.length - 1];
    if (root === null) return;
    if (last && last.root === root && last.at + last.long === at) last.long += 1;
    else out.push({ at, long: 1, root });
  });
  return out;
}
