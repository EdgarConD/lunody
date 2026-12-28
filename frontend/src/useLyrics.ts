import { useCallback, useEffect, useRef, useState } from "react";
import { getLyrics, giveLyrics, hearLyrics, stopLyrics } from "./api";
import type { Lyrics } from "./lyrics";

const LOOK = 1000; // milliseconds between looks while the program works

/** What the person wants done with lyrics, kept on each device. */
export function useSwitch(name: string, otherwise: boolean): [boolean, (on: boolean) => void] {
  const [on, setOn] = useState(() => {
    try {
      return (localStorage.getItem(name) ?? (otherwise ? "on" : "off")) === "on";
    } catch {
      return otherwise;
    }
  });
  const choose = useCallback((next: boolean) => {
    setOn(next);
    try { localStorage.setItem(name, next ? "on" : "off"); } catch { /* private browsing: not remembered */ }
  }, [name]);
  return [on, choose];
}

export type LyricsDesk = ReturnType<typeof useLyrics>;

/** The lyrics of a song. Nobody has to have them: the app only works on them when asked, for this song or for each one that is opened. */
export function useLyrics(songId: string) {
  const [lyrics, setLyrics] = useState<Lyrics | null>(null);
  const [error, setError] = useState("");
  const [shown, setShown] = useSwitch("lyrics", true);
  const [always, setAlways] = useSwitch("lyricsAlways", false);
  const [dialog, setDialog] = useState<"choose" | "write" | null>(null);
  const last = useRef<(() => void) | null>(null); // to try again exactly what failed
  const offered = useRef(false);

  const ask = useCallback(async (request: () => Promise<Lyrics>) => {
    setError("");
    try {
      setLyrics(await request());
    } catch (reason) {
      setError((reason as Error).message);
    }
  }, []);
  const work = useCallback((request: () => Promise<Lyrics>) => {
    setDialog(null);
    setShown(true);
    offered.current = true;
    last.current = () => void ask(request);
    last.current();
  }, [ask, setShown]);
  const hear = useCallback((language: string | null = null) => work(() => hearLyrics(songId, language)), [work, songId]);
  const give = useCallback((text: string) => work(() => giveLyrics(songId, text)), [work, songId]);
  const stop = useCallback(() => void ask(() => stopLyrics(songId)), [ask, songId]);
  const known = lyrics !== null;
  const retry = useCallback(() => (last.current ? last.current() : known ? setDialog("choose") : void ask(() => getLyrics(songId))), [ask, songId, known]);

  useEffect(() => {
    let stale = false;
    getLyrics(songId).then((found) => { if (!stale) setLyrics(found); }, (reason: Error) => { if (!stale) setError(reason.message); });
    return () => { stale = true; };
  }, [songId]);

  // Once for each song that is opened, so that stopping it is respected.
  const none = lyrics?.status === "none" && !lyrics.models.placer.missing && !lyrics.models.writer.missing;
  useEffect(() => {
    if (always && shown && none && !offered.current) hear();
  }, [always, shown, none, hear]);

  const working = lyrics?.status === "working";
  useEffect(() => {
    if (!working) return;
    // A look that fails says nothing about the work: the next one tells.
    const timer = window.setInterval(() => { getLyrics(songId).then(setLyrics, () => undefined); }, LOOK);
    return () => clearInterval(timer);
  }, [songId, working]);

  return { songId, lyrics, error, hear, give, stop, retry, shown, setShown, always, setAlways, dialog, setDialog };
}
