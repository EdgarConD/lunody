import "@fontsource-variable/archivo/wdth.css";
import { StrictMode, useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { actFor } from "./acts";
import { getSong } from "./api";
import { Entrance, type Opening } from "./Entrance";
import { Guard, SameVersion } from "./Guard";
import { Home, inLibrary, MODELS } from "./Home";
import { calm, travel } from "./motion";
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
  const [opening, setOpening] = useState<Opening | null>(null);
  const opened = useCallback(() => setOpening(null), []);

  const shown = useRef<Song | null>(null);
  const place = useRef(0); // how far down the library was
  const show = useCallback((next: Song | null, chosen = false) => {
    const before = shown.current;
    shown.current = next;
    if (before?.id === next?.id) return setSong(next);
    if (!before) place.current = scrollY;
    let entrance: Opening | null = null;
    if (next && !before && chosen && !calm() && !document.hidden) {
      const { title, artist } = inLibrary(next.id) ?? { ...next, artist: "" };
      const box = document.querySelector(`[data-song="${CSS.escape(next.id)}"]`)?.getBoundingClientRect();
      entrance = { act: actFor(title, artist), x: box ? box.left + box.width / 2 : innerWidth / 2, y: box ? box.top + box.height / 2 : innerHeight / 2 };
    }
    travel(() => {
      setSong(next);
      setOpening(entrance);
    }, next ? 0 : place.current, entrance !== null);
  }, []);

  const latest = useRef(0);
  /** Only a song that was chosen in the library has an entrance, not the one the page opens with. */
  const follow = useCallback((change?: Event) => {
    const id = location.hash.slice(1);
    const mine = ++latest.current; // whoever went to another song, or back, before this one came does not want it any more
    setError("");
    if (!id || `#${id}` === MODELS) return show(null);
    settled(id).then(() => getSong(id)).then((song) => { if (mine === latest.current) show(song, change !== undefined); }, (reason: Error) => {
      if (mine !== latest.current) return;
      setError(reason.message);
      show(null);
    });
  }, [show]);

  const reload = useCallback(() => follow(), [follow]);

  useEffect(() => {
    history.scrollRestoration = "manual"; // the page decides, because it changes later than the address
    follow();
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, [follow]);

  useEffect(() => { document.title = song ? `${song.title} | Lunody` : "Lunody"; }, [song]);

  const page = song ? <SongView key={`${song.id} ${song.revision}`} song={song} reload={reload} /> : <Home notice={error} />;
  return <>{page}{opening && <Entrance {...opening} done={opened} />}</>;
}

watchFailures();
createRoot(document.getElementById("root")!).render(<StrictMode><Guard><SameVersion><App /></SameVersion></Guard></StrictMode>);
