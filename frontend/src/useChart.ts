import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Conflict, getSong, saveSong, Unreachable } from "./api";
import { moveChords, moveEdits, moveKeys, type Chart, type Song } from "./music";
import { forgetUnsaved, keepUnsaved, unsavedOf } from "./unsaved";

const AGAIN = 4000; // milliseconds between attempts to save what could not be saved

/** What was left to store of the songs that were closed, each with a function that tries again. */
const left = new Map<string, () => Promise<void>>();

/** Before a song is read again, what was corrected in it has to be there. If it cannot be stored now, it is tried again later. */
export const settled = (songId: string): Promise<void> => left.get(songId)?.().catch(() => undefined) ?? Promise.resolve();

/** Goes on storing a song that is no longer on the screen, until it is done or somebody else corrected it meanwhile. */
export async function finish(songId: string, flush: () => Promise<void>) {
  left.set(songId, flush);
  for (;;) {
    try {
      await flush();
      break;
    } catch (error) {
      if (!(error instanceof Unreachable)) break; // it would fail in the same way
      await new Promise((done) => setTimeout(done, AGAIN));
    }
  }
  if (left.get(songId) === flush) left.delete(songId);
}

/**
 * The editable chart, with undo and automatic saving. What is stored stays in the key of the recording. The rest of the page reads and corrects it
 * in the key the person chose, without having to know that they are different.
 */
export function useChart(song: Song, reload: () => void) {
  // Closing the page or the program halfway leaves here what was not stored. If the song is still as it was then, it goes on from there. If not, the person decides.
  const [before] = useState(() => unsavedOf(song));
  const goesOn = before?.revision === song.revision ? before.chart : null;
  const [offered, setOffered] = useState(goesOn ? null : before);
  const [stored, setStored] = useState<Chart>(() => (goesOn ? { ...song, ...goesOn } : song));
  const [past, setPast] = useState<Chart[]>(goesOn ? [song] : []); // if the program does not take what was left, there is a way back
  const [status, setStatus] = useState<"saved" | "saving" | "failed" | "conflict">(goesOn ? "saving" : "saved");
  const [problem, setProblem] = useState(""); // why it could not be stored, if the program said it
  const pending = useRef<Chart | null>(goesOn);
  const sent = useRef<Chart | null>(null);
  const revision = useRef(song.revision);
  const timer = useRef<number>(undefined);
  const queue = useRef<Promise<unknown>>(Promise.resolve());

  const flush = useCallback((): Promise<void> => {
    clearTimeout(timer.current);
    const run = queue.current.then(async () => {
      const next = pending.current;
      if (!next) return;
      pending.current = null;
      sent.current = next;
      try {
        revision.current = await saveSong(song.id, next, revision.current);
        if (pending.current) keepUnsaved(song.id, pending.current, revision.current);
        else {
          forgetUnsaved(song.id);
          setStatus("saved");
        }
      } catch (error) {
        pending.current ??= next;
        setProblem(error instanceof Unreachable ? "" : (error as Error).message);
        setStatus(error instanceof Conflict ? "conflict" : "failed");
        throw error;
      } finally {
        sent.current = null;
      }
    });
    queue.current = run.catch(() => undefined);
    return run;
  }, [song.id]);

  useEffect(() => {
    if (goesOn) void flush().catch(() => undefined);
  }, []);

  // The program was closed, or the wifi failed: what is pending goes as soon as it answers again.
  useEffect(() => {
    if (status !== "failed") return;
    const again = setInterval(() => void flush().catch(() => undefined), AGAIN);
    return () => clearInterval(again);
  }, [status, flush]);

  const store = useCallback((next: Chart) => {
    setStored(next);
    pending.current = next;
    keepUnsaved(song.id, next, revision.current, sent.current);
    setOffered(null);
    setStatus("saving");
    clearTimeout(timer.current);
    timer.current = window.setTimeout(() => void flush().catch(() => undefined), 500);
  }, [flush, song.id]);

  const edit = useCallback((change: Partial<Chart>) => {
    setPast((p) => [...p.slice(-99), stored]);
    const back = -stored.transpose;
    store({ ...stored, ...change, ...(change.keys && { keys: moveKeys(change.keys, back) }), ...(change.chords && { chords: moveChords(change.chords, back) }), ...(change.jazzEdits && { jazzEdits: moveEdits(change.jazzEdits, back) }) });
  }, [stored, store]);

  const keys = useMemo(() => moveKeys(stored.keys, stored.transpose), [stored.keys, stored.transpose]);
  const chords = useMemo(() => moveChords(stored.chords, stored.transpose), [stored.chords, stored.transpose]);
  const jazzEdits = useMemo(() => moveEdits(stored.jazzEdits, stored.transpose), [stored.jazzEdits, stored.transpose]);
  const chart = useMemo(() => ({ ...stored, keys, chords, jazzEdits }), [stored, keys, chords, jazzEdits]);

  const undo = useCallback(() => {
    if (!past.length) return;
    store(past[past.length - 1]);
    setPast(past.slice(0, -1));
  }, [past, store]);

  /** Puts back what was not stored, over what the song has now. It can be undone. */
  const recover = useCallback(() => {
    if (!offered) return;
    setPast((p) => [...p.slice(-99), stored]);
    store({ ...stored, ...offered.chart });
  }, [offered, stored, store]);

  const discard = useCallback(() => {
    forgetUnsaved(song.id);
    setOffered(null);
  }, [song.id]);

  // Coming back to this tab shows what was corrected meanwhile on another device.
  useEffect(() => {
    const refresh = () => {
      if (document.visibilityState !== "visible") return;
      void queue.current.then(async () => {
        const latest = await getSong(song.id).catch(() => null);
        if (latest && !pending.current && latest.revision > revision.current) reload();
      });
    };
    document.addEventListener("visibilitychange", refresh);
    window.addEventListener("focus", refresh);
    return () => {
      document.removeEventListener("visibilitychange", refresh);
      window.removeEventListener("focus", refresh);
    };
  }, [song.id, reload]);

  useEffect(() => {
    const warn = (event: BeforeUnloadEvent) => { if (pending.current) event.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => {
      void finish(song.id, flush).finally(() => window.removeEventListener("beforeunload", warn));
    };
  }, [flush, song.id]);

  return { chart, edit, undo, canUndo: past.length > 0, status, problem, flush, offered: offered !== null, recover, discard };
}
