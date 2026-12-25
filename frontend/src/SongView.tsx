import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { getExport, mediaUrl } from "./api";
import { Editor } from "./Editor";
import { clock } from "./Home";
import { barsFrom, barsOf, chordName, keyName, lastAtOrBefore, noteNames, putChord, type Chord, type Mode, type Song } from "./music";
import { Sheet } from "./Sheet";
import { useChart } from "./useChart";

const SPEEDS = [0.5, 0.6, 0.7, 0.8, 0.9, 1];

export function SongView({ song, reload }: { song: Song; reload: () => void }) {
  const { chart, edit, undo, canUndo, status, flush } = useChart(song, reload);
  const media = useRef<HTMLVideoElement>(null);
  const wanted = useRef(0);
  const [time, setTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [loop, setLoop] = useState<{ from: number; to: number } | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [error, setError] = useState("");

  const { beats, duration } = song;
  const names = useMemo(() => noteNames(chart.key), [chart.key]);
  const bars = useMemo(() => barsOf({ ...chart, beats }), [chart, beats]);
  const beat = lastAtOrBefore(beats, time + 0.02, (t) => t);
  const position = lastAtOrBefore(chart.chords, beat, (c) => c.beat);
  const current: Chord | undefined = chart.chords[position]?.beat <= beat ? chart.chords[position] : undefined;
  const next = chart.chords[current ? position + 1 : 0];
  const doubtful = chart.chords.filter((c) => c.doubtful).length;

  const seek = useCallback((to: number) => {
    const target = Math.min(Math.max(0, to), duration);
    // Safari on iPad ignores a position set before the file has loaded, so it is applied again then.
    wanted.current = target;
    if (media.current?.readyState) media.current.currentTime = target;
    setTime(target);
  }, [duration]);

  // Follow the player closely while it sounds, and jump back at the end of a repeated section.
  useEffect(() => {
    if (!playing) return;
    let frame = 0;
    const tick = () => {
      const now = media.current?.currentTime ?? 0;
      const first = loop && bars[Math.min(loop.from, loop.to)];
      const last = loop && bars[Math.max(loop.from, loop.to)];
      if (first && last) {
        const start = beats[first.first];
        const end = beats[last.last] ?? duration;
        if (now >= end - 0.02 || now < start - 0.1) seek(start);
        else setTime(now);
      } else setTime(now);
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [playing, loop, bars, beats, duration, seek]);

  useEffect(() => { if (media.current) media.current.playbackRate = speed; }, [speed]);

  const toggle = useCallback(() => {
    const player = media.current;
    if (!player) return;
    if (!player.paused) player.pause();
    else {
      setSelected(null);
      player.play().catch(() => setError("Tu navegador no puede reproducir este archivo. Prueba con Chrome o Edge."));
    }
  }, []);

  const select = useCallback((to: number) => {
    seek(beats[to]);
    if (media.current?.paused) setSelected(to); // while the song plays, a click only jumps
  }, [beats, seek]);

  const nextDoubt = () => {
    media.current?.pause();
    const rest = chart.chords.filter((c) => c.doubtful && c.beat !== selected);
    const found = rest.find((c) => c.beat > (selected ?? -1)) ?? rest[0];
    if (found) select(found.beat);
  };

  useEffect(() => {
    const press = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      const typing = target.matches("input:not([type=range]):not([type=checkbox])");
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z" && !typing) {
        event.preventDefault();
        undo();
      } else if (event.key === "Escape") setSelected(null);
      else if (typing || event.ctrlKey || event.metaKey || event.altKey) return;
      else if (event.key === " " && !target.matches("button, a, select, input")) {
        event.preventDefault();
        toggle();
      } else if ((event.key === "ArrowLeft" || event.key === "ArrowRight") && !target.matches("select, input")) {
        event.preventDefault();
        const from = selected ?? beat;
        select(Math.min(Math.max(0, from + (event.key === "ArrowLeft" ? -1 : 1)), beats.length - 1));
      }
    };
    window.addEventListener("keydown", press);
    return () => window.removeEventListener("keydown", press);
  }, [undo, toggle, select, selected, beat, beats.length]);

  async function save(format: "pdf" | "text") {
    setError("");
    try {
      await flush();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(await getExport(song.id, format));
      link.download = `${chart.title.replace(/[\\/:*?"<>|]/g, "_")} - acordes.${format === "pdf" ? "pdf" : "txt"}`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
    } catch (reason) {
      setError((reason as Error).message);
    }
  }

  return (
    <div className="song">
      <header className="stage">
        <div className="top">
          <a href="#" className="back">Tus canciones</a>
          <input className="title" aria-label="Título" value={chart.title} maxLength={200}
            onChange={(e) => { if (e.target.value.trim()) edit({ title: e.target.value }); }} />
          <span className={`status ${status}`} role="status">
            {{ saved: "Guardado", saving: "Guardando", failed: "Sin guardar", conflict: "Sin guardar" }[status]}
          </span>
          <button onClick={undo} disabled={!canUndo}>Deshacer</button>
          <button onClick={() => void save("text")}>Exportar texto</button>
          <button className="primary" onClick={() => void save("pdf")}>Exportar PDF</button>
        </div>
        <div className="now">
          <div className="chords">
            <strong className="current" aria-label="Acorde actual">{current ? chordName(current, names) : " "}</strong>
            <span className="next">{next ? <>sigue <b>{chordName(next, names)}</b></> : " "}</span>
          </div>
          <video ref={media} src={mediaUrl(song.id)} preload="auto" className={song.video ? "" : "sound-only"} playsInline
            onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onEnded={() => setPlaying(false)}
            onLoadedMetadata={(e) => { e.currentTarget.playbackRate = speed; e.currentTarget.currentTime = wanted.current; }}
            onError={() => setError("No se pudo cargar el audio de esta canción.")} />
        </div>
        <div className="transport">
          <button className="play" onClick={toggle} aria-label={playing ? "Pausar" : "Reproducir"}>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d={playing ? "M6 4h4v16H6zM14 4h4v16h-4z" : "M7 4l13 8-13 8z"} /></svg>
          </button>
          <span className="time">{clock(time)}</span>
          <input type="range" aria-label="Posición en la canción" min={0} max={duration} step={0.1} value={time}
            onChange={(e) => seek(Number(e.target.value))} />
          <span className="time">{clock(duration)}</span>
          <label>Velocidad
            <select value={speed} onChange={(e) => setSpeed(Number(e.target.value))}>
              {SPEEDS.map((s) => <option key={s} value={s}>{Math.round(s * 100)} %</option>)}
            </select>
          </label>
          <label className="check">
            <input type="checkbox" checked={loop !== null} onChange={(e) => {
              const here = lastAtOrBefore(bars, selected ?? beat, (b) => b.first);
              setLoop(e.target.checked ? { from: here, to: Math.min(here + 3, bars.length - 1) } : null);
            }} />
            Repetir
          </label>
          {loop && (
            <span className="loop">
              {(["from", "to"] as const).map((end) => (
                <label key={end}>{end === "from" ? "del compás" : "al"}
                  <select value={Math.min(loop[end], bars.length - 1)} onChange={(e) => setLoop({ ...loop, [end]: Number(e.target.value) })}>
                    {bars.map((b, i) => <option key={b.first} value={i}>{b.number}</option>)}
                  </select>
                </label>
              ))}
            </span>
          )}
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        {status === "conflict" && (
          <p className="error" role="alert">
            Esta canción se corrigió en otro dispositivo. Tus últimos cambios aquí no se guardaron.{" "}
            <button onClick={reload}>Cargar la versión guardada</button>
          </p>
        )}
      </header>

      <div className="facts">
        <label>Tonalidad
          <select value={`${chart.key.tonic} ${chart.key.mode}`} onChange={(e) => {
            const [tonic, mode] = e.target.value.split(" ");
            edit({ key: { tonic: Number(tonic), mode: mode as Mode } });
          }}>
            {(["major", "minor"] as const).flatMap((mode) => Array.from({ length: 12 }, (_, tonic) => (
              <option key={mode + tonic} value={`${tonic} ${mode}`}>{keyName({ tonic, mode })}</option>
            )))}
          </select>
        </label>
        <label>Pulsos por compás
          <select value={chart.beatsPerBar} onChange={(e) => {
            const beatsPerBar = Number(e.target.value);
            const start = chart.bars[0] ?? 0;
            edit({ beatsPerBar, bars: barsFrom([], start % beatsPerBar, beatsPerBar, beats.length) });
          }}>
            {[2, 3, 4, 5, 6, 7].map((n) => <option key={n}>{n}</option>)}
          </select>
        </label>
        <span>{song.tempo} pulsos por minuto</span>
        {doubtful > 0
          ? <button className="doubts" onClick={nextDoubt}>Revisar el siguiente dudoso (quedan {doubtful})</button>
          : <span>No quedan acordes dudosos</span>}
      </div>

      <Sheet bars={bars} chords={chart.chords} names={names} beatsPerBar={chart.beatsPerBar} beat={beat}
        selected={selected} loop={loop} playing={playing} onSelect={select} />

      {selected !== null && (
        <Editor key={selected} beat={selected} chords={chart.chords} names={names}
          opensBar={bars.some((b) => b.first === selected)}
          onChange={(chords) => edit({ chords })}
          onPut={(chord) => edit({ chords: putChord(chart.chords, chord) })}
          onConfirm={() => {
            edit({ chords: chart.chords.map((c) => (c.beat === selected ? { ...c, doubtful: false } : c)) });
            nextDoubt();
          }}
          onOpenBar={() => edit({ bars: barsFrom(chart.bars, selected, chart.beatsPerBar, beats.length) })}
          onClose={() => setSelected(null)} />
      )}
    </div>
  );
}
