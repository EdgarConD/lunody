import { useCallback, useEffect, useRef, useState } from "react";
import { saveSong } from "./api";
import type { Chart, Song } from "./music";

/** The editable chart, with undo and automatic saving. */
export function useChart(song: Song) {
  const [chart, setChart] = useState<Chart>(song);
  const [past, setPast] = useState<Chart[]>([]);
  const [status, setStatus] = useState<"saved" | "saving" | "failed">("saved");
  const pending = useRef<Chart | null>(null);
  const timer = useRef<number>(undefined);
  const queue = useRef<Promise<unknown>>(Promise.resolve());

  const flush = useCallback((): Promise<void> => {
    clearTimeout(timer.current);
    const run = queue.current.then(async () => {
      const next = pending.current;
      if (!next) return;
      pending.current = null;
      try {
        await saveSong(song.id, next);
        if (!pending.current) setStatus("saved");
      } catch (error) {
        pending.current ??= next;
        setStatus("failed");
        throw error;
      }
    });
    queue.current = run.catch(() => undefined);
    return run;
  }, [song.id]);

  const store = useCallback((next: Chart) => {
    setChart(next);
    pending.current = next;
    setStatus("saving");
    clearTimeout(timer.current);
    timer.current = window.setTimeout(() => void flush().catch(() => undefined), 500);
  }, [flush]);

  const edit = useCallback((change: Partial<Chart>) => {
    setPast((p) => [...p.slice(-99), chart]);
    store({ ...chart, ...change });
  }, [chart, store]);

  const undo = useCallback(() => {
    if (!past.length) return;
    store(past[past.length - 1]);
    setPast(past.slice(0, -1));
  }, [past, store]);

  useEffect(() => {
    const warn = (event: BeforeUnloadEvent) => { if (pending.current) event.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => {
      window.removeEventListener("beforeunload", warn);
      void flush().catch(() => undefined);
    };
  }, [flush]);

  return { chart, edit, undo, canUndo: past.length > 0, status, flush };
}
