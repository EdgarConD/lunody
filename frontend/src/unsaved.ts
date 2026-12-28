import type { Chart, Song } from "./music";

/** The corrections of a song that the program has not stored yet, and the revision they were made on. They stay in the browser in case the page or the program closes. */
export interface Unsaved { chart: Chart; revision: number }

const nameOf = (songId: string) => `unsaved ${songId}`;

export function chartOf({ title, keys, beatsPerBar, bars, chords, jazzKept, jazzPicks, jazzEdits, jazzLevel, transpose }: Chart): Chart {
  return { title, keys, beatsPerBar, bars, chords, jazzKept, jazzPicks, jazzEdits, jazzLevel, transpose };
}

export function keepUnsaved(songId: string, chart: Chart, revision: number) {
  try { localStorage.setItem(nameOf(songId), JSON.stringify({ chart: chartOf(chart), revision })); } catch { /* private browsing or no room: only this page has them */ }
}

export function forgetUnsaved(songId: string) {
  try { localStorage.removeItem(nameOf(songId)); } catch { /* there was nothing */ }
}

/** The order of the names inside an object says nothing: the program writes them in its own. */
const plain = (value: unknown): string => JSON.stringify(value, (_, inside) =>
  inside && typeof inside === "object" && !Array.isArray(inside) ? Object.fromEntries(Object.entries(inside).filter(([, one]) => one != null && one !== false).sort(([a], [b]) => (a < b ? -1 : 1))) : inside);

/** What was left to store of this song, unless it has it already. */
export function unsavedOf(song: Song): Unsaved | null {
  try {
    const found = JSON.parse(localStorage.getItem(nameOf(song.id)) ?? "null") as Unsaved | null;
    if (found && plain(found.chart) !== plain(chartOf(song))) return found;
  } catch { /* it cannot be read */ }
  forgetUnsaved(song.id);
  return null;
}
