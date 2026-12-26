import "@fontsource-variable/archivo/wdth.css";
import { StrictMode, useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { getSong } from "./api";
import { Guard, SameVersion } from "./Guard";
import { Home } from "./Home";
import type { Song } from "./music";
import { SongView } from "./SongView";
import "./style.css";

function App() {
  const [song, setSong] = useState<Song | null>(null);
  const [error, setError] = useState("");

  const follow = useCallback(() => {
    const id = location.hash.slice(1);
    setError("");
    if (!id) return setSong(null);
    getSong(id).then(setSong, (reason: Error) => {
      setError(reason.message);
      setSong(null);
    });
  }, []);

  useEffect(() => {
    follow();
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, [follow]);

  useEffect(() => { document.title = song ? `${song.title} | Chord Maker` : "Chord Maker"; }, [song]);

  return song ? <SongView key={`${song.id} ${song.revision}`} song={song} reload={follow} /> : <Home notice={error} />;
}

createRoot(document.getElementById("root")!).render(<StrictMode><Guard><SameVersion><App /></SameVersion></Guard></StrictMode>);
