import { useCallback, useEffect, useState } from "react";
import { getLyrics, giveLyrics, hearLyrics } from "./api";
import type { Lyrics } from "./lyrics";

const LOOK = 1000; // milliseconds between looks while the program works

/** The lyrics of a song while they are shown. If nobody asked for them yet and nothing has to be downloaded, the app writes them by itself. */
export function useLyrics(songId: string) {
  const [lyrics, setLyrics] = useState<Lyrics | null>(null);
  const [error, setError] = useState("");

  const ask = useCallback(async (request: Promise<Lyrics>) => {
    setError("");
    try {
      setLyrics(await request);
    } catch (reason) {
      setError((reason as Error).message);
    }
  }, []);
  const hear = useCallback((language: string | null = null) => ask(hearLyrics(songId, language)), [ask, songId]);
  const give = useCallback((text: string) => ask(giveLyrics(songId, text)), [ask, songId]);

  useEffect(() => {
    let stale = false;
    getLyrics(songId).then((found) => {
      if (stale) return;
      setLyrics(found);
      if (found.status === "none" && !found.missing.hear) void hear();
    }, (reason: Error) => { if (!stale) setError(reason.message); });
    return () => { stale = true; };
  }, [songId, hear]);

  const working = lyrics?.status === "working";
  useEffect(() => {
    if (!working) return;
    // A look that fails says nothing about the work: the next one tells.
    const timer = window.setInterval(() => { getLyrics(songId).then(setLyrics, () => undefined); }, LOOK);
    return () => clearInterval(timer);
  }, [songId, working]);

  return { lyrics, error, hear, give };
}
