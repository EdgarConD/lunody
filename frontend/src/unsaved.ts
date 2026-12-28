import type { Chart, Song } from "./music";

/** The corrections of a song that the program has not stored yet, and the revision they were made on. They stay in the browser in case the page or the program closes.
 * `sent` is what was on its way to the program then: if it arrived, the next revision is that one and nobody else's. */
export interface Unsaved { chart: Chart; revision: number; sent?: Chart | null }

const nameOf = (songId: string) => `unsaved ${songId}`;

export function chartOf({ title, keys, beatsPerBar, bars, chords, jazzKept, jazzPicks, jazzEdits, jazzLevel, transpose }: Chart): Chart {
  return { title, keys, beatsPerBar, bars, chords, jazzKept, jazzPicks, jazzEdits, jazzLevel, transpose };
}

export function keepUnsaved(songId: string, chart: Chart, revision: number, sent: Chart | null = null) {
  try { localStorage.setItem(nameOf(songId), JSON.stringify({ chart: chartOf(chart), revision, sent: sent && chartOf(sent) })); } catch { /* private browsing or no room: only this page has them */ }
}

export function forgetUnsaved(songId: string) {
  try { localStorage.removeItem(nameOf(songId)); } catch { /* there was nothing */ }
}

const wordsOf = (songId: string) => `words ${songId}`;

/** What someone is writing over the lyrics `now`: closing the window, the page or the program does not lose it. */
export function keepWords(songId: string, now: string, draft: string) {
  try { localStorage.setItem(wordsOf(songId), JSON.stringify({ now, draft })); } catch { /* private browsing or no room: only the window has it */ }
}

export function forgetWords(songId: string) {
  try { localStorage.removeItem(wordsOf(songId)); } catch { /* there was nothing */ }
}

/** What was left half written, if the lyrics are still the ones it was written over. */
export function keptWords(songId: string, now: string): string | null {
  try {
    const found = JSON.parse(localStorage.getItem(wordsOf(songId)) ?? "null") as { now: string; draft: string } | null;
    if (found?.now === now) return found.draft;
  } catch { /* it cannot be read */ }
  forgetWords(songId);
  return null;
}

/** The order of the names inside an object says nothing: the program writes them in its own. */
const plain = (value: unknown): string => JSON.stringify(value, (_, inside) =>
  inside && typeof inside === "object" && !Array.isArray(inside) ? Object.fromEntries(Object.entries(inside).filter(([, one]) => one != null && one !== false).sort(([a], [b]) => (a < b ? -1 : 1))) : inside);

/** What was left to store of this song, unless it has it already. */
export function unsavedOf(song: Song): Unsaved | null {
  try {
    const found = JSON.parse(localStorage.getItem(nameOf(song.id)) ?? "null") as Unsaved | null;
    const now = plain(chartOf(song));
    if (found && plain(found.chart) !== now) {
      const { chart, revision, sent } = found;
      return { chart, revision: sent && song.revision === revision + 1 && plain(sent) === now ? song.revision : revision };
    }
  } catch { /* it cannot be read */ }
  forgetUnsaved(song.id);
  return null;
}
