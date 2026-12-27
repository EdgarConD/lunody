import "@fontsource-variable/archivo/wdth.css";
import { StrictMode, useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { getSong } from "./api";
import { Guard, SameVersion } from "./Guard";
import { Home, MODELS } from "./Home";
import { travel } from "./motion";
import type { Song } from "./music";
import { watchFailures } from "./reporting";
import { SongView } from "./SongView";
import "./style.css";
import { tagOf, useTongue } from "./translate";
import { settled } from "./useChart";

function App() {
  const tongue = useTongue();
  useEffect(() => { document.documentElement.lang = tagOf(tongue); }, [tongue]);
  const [song, setSong] = useState<Song | null>(null);
  const [error, setError] = useState("");

  const shown = useRef<Song | null>(null);
  const place = useRef(0); // how far down the library was
  const show = useCallback((next: Song | null) => {
    const before = shown.current;
    shown.current = next;
    if (before?.id === next?.id) return setSong(next);
    if (!before) place.current = scrollY;
    travel(() => setSong(next), next ? 0 : place.current);
  }, []);

  const latest = useRef(0);
  const follow = useCallback(() => {
    const id = location.hash.slice(1);
    const mine = ++latest.current; // whoever went to another song, or back, before this one came does not want it any more
    setError("");
    if (!id || `#${id}` === MODELS) return show(null);
    settled(id).then(() => getSong(id)).then((song) => { if (mine === latest.current) show(song); }, (reason: Error) => {
      if (mine !== latest.current) return;
      setError(reason.message);
      show(null);
    });
  }, [show]);

  useEffect(() => {
    history.scrollRestoration = "manual"; // the page decides, because it changes later than the address
    follow();
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, [follow]);

  useEffect(() => { document.title = song ? `${song.title} | Harmoscope` : "Harmoscope"; }, [song]);

  return song ? <SongView key={`${song.id} ${song.revision}`} song={song} reload={follow} /> : <Home notice={error} />;
}

watchFailures();
createRoot(document.getElementById("root")!).render(<StrictMode><Guard><SameVersion><App /></SameVersion></Guard></StrictMode>);
