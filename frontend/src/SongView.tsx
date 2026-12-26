import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Appearance } from "./Appearance";
import { getExport, getMelody, getMidi, getOptions, getPlan, mediaUrl } from "./api";
import { Diagrams, InstrumentMenu, savedInstrument, type Instrument } from "./Diagrams";
import { Editor } from "./Editor";
import { clock } from "./Home";
import { barsFrom, barsOf, chordName, chosen, jazzChords, keyAt, keyName, lastAtOrBefore, movePlan, placesIn, putChord, putKey, secondsAt, type Chord, type Plan, type Song, type SungNote } from "./music";
import { LyricsRow } from "./LyricsRow";
import { KeyMenu } from "./KeyMenu";
import { KeyOptions, readKey } from "./KeyOptions";
import { Answers, LevelChoice, Proposal } from "./Jazz";
import { Menu } from "./Menu";
import { Sheet } from "./Sheet";
import { Sign } from "./Sign";
import { Player } from "./player";
import { follow, setChordLevel, setRecordingLevel } from "./sound";
import { useChart } from "./useChart";
import { Voice } from "./Voice";

const SPEEDS = [0.5, 0.6, 0.7, 0.8, 0.9, 1];
/** How loud the recording and the chords sound, from 0 to 1, the same in both versions. Kept on each device. */
interface Levels { song: number; chords: number }
const LEVELS: Levels = { song: 0.5, chords: 0.6 };

function savedLevels(): Levels {
  try {
    const read = (name: string) => JSON.parse(localStorage.getItem(name) ?? "null");
    // Up to 0.11.2 each version had its own; those of the jazz version are where both could be heard.
    return { ...LEVELS, ...(read("volume") ?? read("levels")?.jazz) };
  } catch {
    return LEVELS;
  }
}

/** Milliseconds the chords go ahead of the beat, for whoever likes them so. Kept on each device. */
const EARLY = [150, 125, 100, 75, 50, 25, 0, -25, -50, -75, -100, -125, -150];

function savedEarly(): number {
  try {
    const found = Number(localStorage.getItem("chordsEarly"));
    return EARLY.includes(found) ? found : 0;
  } catch {
    return 0;
  }
}

function savedShown(what: "voice" | "lyrics"): boolean {
  try {
    return localStorage.getItem(what) !== "off";
  } catch {
    return true;
  }
}

function remember(name: string, value: string) {
  try { localStorage.setItem(name, value); } catch { /* private browsing: not remembered */ }
}

export function SongView({ song, reload }: { song: Song; reload: () => void }) {
  const { chart, edit, undo, canUndo, status, flush } = useChart(song, reload);
  const [player, setPlayer] = useState<Player | null>(null);
  const picture = useRef<HTMLVideoElement>(null);
  const [pictured, setPictured] = useState(song.video);
  const [time, setTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [loop, setLoop] = useState<{ from: number; to: number } | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [jazz, setJazz] = useState(false);
  const [found, setPlan] = useState<Plan | null>(null);
  const [heard, setMelody] = useState<SungNote[] | null>(null);
  const [unheard, setUnheard] = useState(false);
  const [showVoice, setShowVoice] = useState(() => savedShown("voice"));
  const [showLyrics, setShowLyrics] = useState(() => savedShown("lyrics"));
  const [instrument, setInstrument] = useState(savedInstrument);
  const [levels, setLevels] = useState(savedLevels);
  const withChords = levels.chords > 0;
  const [early, setEarly] = useState(savedEarly);

  const { beats, duration } = song;
  const nameOf = (chord: Chord) => chordName(chord, keyAt(chart.keys, chord.beat));
  const bars = useMemo(() => barsOf({ ...chart, beats }), [chart, beats]);
  const { jazzKept: kept, jazzPicks: picks, transpose } = chart;
  // The plan comes in the key the song had when it was asked for, and the voice in the one of the recording.
  const plan = useMemo(() => found && movePlan(found, transpose - found.transpose), [found, transpose]);
  const melody = useMemo(() => (heard && transpose ? heard.map((n) => ({ ...n, note: n.note + transpose })) : heard), [heard, transpose]);
  const shown = useMemo(() => (jazz && plan ? jazzChords(plan, kept, picks) : chart.chords), [jazz, plan, kept, picks, chart.chords]);
  const used = useMemo(() => (jazz && plan ? plan.changes.flatMap((c) => (kept.includes(c.beat) ? [] : chosen(c, picks) ?? [])) : []), [jazz, plan, kept, picks]);
  const changed = useMemo(() => new Set(used.flatMap((c) => c.chords.map((one) => one.beat))), [used]);
  const clashing = useMemo(() => new Set(used.flatMap((c) => c.clash?.beats ?? [])), [used]);
  const onset = useCallback((b: number) => secondsAt(beats, b, duration), [beats, duration]);
  const halves = useMemo(() => new Set(shown.map((c) => c.beat).filter((b) => b % 1 !== 0)), [shown]);
  const whole = lastAtOrBefore(beats, time + 0.02, (t) => t);
  const beat = halves.has(whole + 0.5) && time + 0.02 >= onset(whole + 0.5) ? whole + 0.5 : whole;
  const changes = useMemo(() => shown.map((c) => ({ start: onset(c.beat), name: chordName(c, keyAt(chart.keys, c.beat)) })), [shown, onset, chart.keys]);
  const position = lastAtOrBefore(shown, beat, (c) => c.beat);
  const current: Chord | undefined = shown[position]?.beat <= beat ? shown[position] : undefined;
  const key = keyAt(chart.keys, selected ?? beat);
  const next = shown[current ? position + 1 : 0];
  const doubtful = chart.chords.filter((c) => c.doubtful).length;

  const seek = useCallback((to: number) => {
    if (!player) return;
    player.currentTime = to;
    setTime(player.currentTime);
  }, [player]);

  useEffect(() => {
    const opened = new Player(song.id, duration, song.transpose);
    opened.onPlaying = setPlaying;
    opened.onWaiting = setWaiting;
    opened.onError = () => setError("No se pudo cargar el audio de esta canción. Comprueba que Chord Maker siga abierto y vuelve a pulsar Reproducir.");
    setPlayer(opened);
    return () => opened.close();
  }, [song.id, song.transpose, duration]);

  // Follow the player closely while it sounds, and jump back at the end of a repeated section.
  useEffect(() => {
    if (!playing || !player) return;
    let frame = 0;
    const tick = () => {
      const now = player.currentTime;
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
  }, [player, playing, loop, bars, beats, duration, seek]);

  // The picture has no sound of its own and goes where the recording is.
  useEffect(() => {
    const video = picture.current;
    if (!video || !player) return;
    const match = () => {
      const behind = player.currentTime - video.currentTime;
      // While it plays, a jump would be seen, so a small distance is made up little by little.
      video.playbackRate = playing ? speed * (1 + Math.max(-0.1, Math.min(0.1, behind / 5))) : speed;
      if (!video.seeking && Math.abs(behind) > (playing ? 1 : 0.05)) video.currentTime = player.currentTime;
      if (playing === video.paused) void (playing ? video.play().catch(() => undefined) : video.pause());
    };
    match();
    const timer = window.setInterval(match, 500);
    return () => clearInterval(timer);
  }, [player, playing, speed, pictured]);

  useEffect(() => { if (player) player.playbackRate = speed; }, [player, speed]);
  useEffect(() => { if (player) player.semitones = transpose; }, [player, transpose]);
  useEffect(() => {
    setChordLevel(levels.chords);
    setRecordingLevel(levels.song);
  }, [levels.song, levels.chords]);

  // Get them ready, so they are there when a chord is touched. The editor reports any failure.
  useEffect(() => { getOptions(song.id, 0, 1).catch(() => undefined); }, [song.id]);

  // The server works on the saved chart, so ask again once a correction is stored.
  const saved = status === "saved";
  useEffect(() => {
    if (!jazz || !saved) return;
    let stale = false;
    getPlan(song.id).then((found) => { if (!stale) setPlan(found); }, (reason: Error) => { if (!stale) setError(reason.message); });
    return () => { stale = true; };
  }, [jazz, saved, song.id, chart.chords, chart.keys, chart.bars, chart.beatsPerBar, kept, picks, chart.jazzLevel]);

  // The melody is written in the key and the chords of the chart, so it follows the corrections too.
  useEffect(() => {
    if (!showVoice || !saved) return;
    let stale = false;
    getMelody(song.id).then((found) => { if (!stale) { setMelody(found); setUnheard(false); } }, () => { if (!stale) setUnheard(true); });
    return () => { stale = true; };
  }, [showVoice, saved, song.id, chart.chords, chart.keys]);

  useEffect(() => {
    if (!player || !playing || !withChords) return;
    // In a repeated section nothing past its end may sound.
    const last = loop ? beats[bars[Math.max(loop.from, loop.to)]?.last] ?? duration : duration;
    const timed = shown.map((chord, i) => ({ chord, start: onset(chord.beat), end: Math.min(last, i + 1 < shown.length ? onset(shown[i + 1].beat) : duration) }));
    return follow(player, timed.filter((c) => c.start < last - 0.02), early / 1000);
  }, [player, playing, withChords, shown, beats, onset, bars, loop, duration, early]);

  const showJazz = (on: boolean) => {
    setJazz(on);
    setPlan(null);
    setSelected(null);
  };

  const setLevel = (which: keyof Levels, value: number) => {
    const next = { ...levels, [which]: value };
    setLevels(next);
    remember("volume", JSON.stringify(next));
  };

  const chooseInstrument = (next: Instrument) => {
    setInstrument(next);
    remember("diagrams", next);
  };

  const toggle = useCallback(() => {
    if (!player) return;
    if (!player.paused) player.pause();
    else {
      setSelected(null);
      setError("");
      player.play();
    }
  }, [player]);

  const select = useCallback((to: number) => {
    seek(onset(to));
    if (player?.paused) setSelected(to); // while the song plays, a click only jumps
  }, [onset, seek, player]);

  /** Go to a moment of the song. While a chord is open, the panel follows to the one that sounds there. */
  const visit = useCallback((to: number) => {
    seek(to);
    if (player?.paused) setSelected((open) => (open === null ? null : lastAtOrBefore(beats, to + 0.02, (t) => t)));
  }, [seek, player, beats]);

  const nextDoubt = () => {
    player?.pause();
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
        const places = placesIn(0, beats.length, (half) => halves.has(half));
        const to = event.key === "ArrowLeft" ? places.filter((b) => b < from).pop() : places.find((b) => b > from);
        if (to !== undefined) select(to);
      }
    };
    window.addEventListener("keydown", press);
    return () => window.removeEventListener("keydown", press);
  }, [undo, toggle, select, selected, beat, beats.length, halves]);

  async function save(format: "pdf" | "text" | "midi") {
    setError("");
    try {
      await flush();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(await (format === "midi" ? getMidi(song.id) : getExport(song.id, format, jazz ? "jazz" : "original")));
      const name = `${format === "midi" ? "voz" : `acordes${jazz ? " jazz" : ""}`}${transpose ? ` en ${keyName(chart.keys[0])}` : ""}`;
      const contents = `${name}.${{ pdf: "pdf", text: "txt", midi: "mid" }[format]}`;
      link.download = `${chart.title.replace(/[\\/:*?"<>|]/g, "_")} - ${contents}`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
    } catch (reason) {
      setError((reason as Error).message);
    }
  }

  return (
    <div className={`song${selected !== null ? " editing" : ""}`}>
      <header className={`stage${pictured ? " with-video" : ""}${instrument === "none" ? "" : ` with-diagrams ${instrument}`}`}>
        <div className="top">
          <a href="#" className="back">Canciones</a>
          <input className="title" aria-label="Título" value={chart.title} maxLength={200}
            onChange={(e) => { if (e.target.value.trim()) edit({ title: e.target.value }); }} />
          <span className={`status ${status}`} role="status">
            {status === "saved" ? canUndo && "Guardado" : { saving: "Guardando", failed: "Sin guardar", conflict: "Sin guardar" }[status]}
          </span>
          {/* Before the buttons, so it takes room from the title and they stay where they are. */}
          {jazz && <LevelChoice level={chart.jazzLevel} onChange={(jazzLevel) => edit({ jazzLevel })} />}
          <div className="versions" role="group" aria-label="Versión">
            <button aria-pressed={!jazz} onClick={() => showJazz(false)}>Original</button>
            <button aria-pressed={jazz} onClick={() => showJazz(true)}>Jazz</button>
          </div>
          <button className="undo" onClick={undo} disabled={!canUndo} aria-label="Deshacer" title="Deshacer">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5L4 10l5 5M4.5 10H14a5 5 0 0 1 0 10h-3" /></svg>
          </button>
          <InstrumentMenu instrument={instrument} onChange={chooseInstrument} />
          <Appearance />
          <Menu label="Exportar" className="export">
            {(close) => ([["pdf", "PDF", "para leer o imprimir"], ["text", "Texto", "para editar en el Bloc de notas"], ["midi", "MIDI", "la melodía de la voz"]] as const).map(([format, name, use]) => (
              <button key={format} onClick={() => { close(); void save(format); }}><b>{name}</b>{use}</button>
            ))}
          </Menu>
        </div>
        <div className="chords">
          <strong className="current" aria-label="Acorde actual" style={{ "--letters": current ? nameOf(current).length : 1 } as React.CSSProperties}>{current ? nameOf(current) : " "}</strong>
          <span className="next">{next ? <>sigue <b>{nameOf(next)}</b></> : " "}</span>
        </div>
        {instrument !== "none" && <Diagrams instrument={instrument} current={current} next={next} keys={chart.keys} />}
        {pictured && <video ref={picture} src={mediaUrl(song.id)} preload="auto" muted playsInline onError={() => setPictured(false)} />}
        {showVoice && <Voice notes={melody} failed={unheard} time={time} beats={beats} chords={chart.chords} keys={chart.keys} onSeek={visit} />}
        <div className="transport">
          <button className={`play${waiting ? " waiting" : ""}`} aria-busy={waiting} onClick={toggle} aria-label={playing ? "Pausar" : "Reproducir"}>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d={playing ? "M6 4h4v16H6zM14 4h4v16h-4z" : "M7 4l13 8-13 8z"} /></svg>
          </button>
          <span className="time">{clock(time)}</span>
          <input type="range" aria-label="Posición en la canción" min={0} max={duration} step={0.1} value={time}
            onChange={(e) => seek(Number(e.target.value))} />
          <span className="time">{clock(duration)}</span>
          <KeyMenu keys={chart.keys} by={transpose} onChange={(by) => edit({ transpose: by })} />
          <label><span className="word">Velocidad</span>
            <select aria-label="Velocidad" value={speed} onChange={(e) => setSpeed(Number(e.target.value))}>
              {SPEEDS.map((s) => <option key={s} value={s}>{Math.round(s * 100)} %</option>)}
            </select>
          </label>
          <span className="loop">
            <button aria-pressed={loop !== null} onClick={() => {
              const here = lastAtOrBefore(bars, selected ?? beat, (b) => b.first);
              setLoop(loop ? null : { from: here, to: Math.min(here + 3, bars.length - 1) });
            }}>Repetir</button>
            {loop && (["from", "to"] as const).map((end) => (
              <label key={end}>{end === "from" ? "del" : "al"}
                <select aria-label={end === "from" ? "Repetir desde el compás" : "Repetir hasta el compás"} value={Math.min(loop[end], bars.length - 1)}
                  onChange={(e) => setLoop({ ...loop, [end]: Number(e.target.value) })}>
                  {bars.map((b, i) => <option key={b.first} value={i}>{b.number}</option>)}
                </select>
              </label>
            ))}
          </span>
          <Menu label="Sonido" className="sound">
            {() => (
              <>
                {([["song", "Música"], ["chords", "Acordes"]] as const).map(([which, name]) => (
                  <label key={which}>{name}
                    <input type="range" aria-label={`Volumen: ${name.toLowerCase()}`} min={0} max={1} step={0.05} value={levels[which]}
                      onChange={(e) => setLevel(which, Number(e.target.value))} />
                  </label>
                ))}
                {withChords && (
                  <label>Entran
                    <select aria-label="Cuándo entran los acordes" value={early} onChange={(e) => { setEarly(Number(e.target.value)); remember("chordsEarly", e.target.value); }}>
                      {EARLY.map((ms) => <option key={ms} value={ms}>{ms === 0 ? "a tiempo" : `${Math.abs(ms)} ms ${ms > 0 ? "antes" : "después"}`}</option>)}
                    </select>
                  </label>
                )}
                <label className="check">
                  <input type="checkbox" checked={showVoice} onChange={(e) => { setShowVoice(e.target.checked); remember("voice", e.target.checked ? "on" : "off"); }} />
                  Ver las notas de la voz
                </label>
                <label className="check">
                  <input type="checkbox" checked={showLyrics} onChange={(e) => { setShowLyrics(e.target.checked); remember("lyrics", e.target.checked ? "on" : "off"); }} />
                  Ver la letra
                </label>
              </>
            )}
          </Menu>
        </div>
        {showLyrics && <LyricsRow songId={song.id} time={time} duration={duration} changes={changes} onSeek={visit} />}
        {error && <p className="error" role="alert">{error}</p>}
        {status === "conflict" && (
          <p className="error" role="alert">
            Esta canción se corrigió en otro dispositivo. Tus últimos cambios aquí no se guardaron.{" "}
            <button onClick={reload}>Cargar la versión guardada</button>
          </p>
        )}
      </header>

      {/* Both versions take one line here, so changing between them does not move the sheet. */}
      <div className="facts">
        {jazz ? <Answers plan={plan} used={used} level={chart.jazzLevel} onGo={select} /> : (
          <>
            <label title="Corrige cómo se escriben las notas. Para mover la canción, usa Tono">Escrita en
              <select value={`${key.tonic} ${key.mode}`} onChange={(e) => edit({ keys: putKey(chart.keys, key.beat, readKey(e.target.value)) })}>
                <KeyOptions />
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
            <span>{song.tempo} BPM</span>
            {doubtful > 0
              ? <button className="doubts" onClick={nextDoubt}><Sign of="?" /> Revisar dudosos ({doubtful})</button>
              : <span>No quedan acordes dudosos</span>}
          </>
        )}
      </div>

      <Sheet bars={bars} chords={shown} keys={chart.keys} beatsPerBar={chart.beatsPerBar} beat={beat} doubts={!jazz} changed={changed} clashing={clashing}
        selected={selected} loop={loop} playing={playing} onSelect={select} />

      {selected !== null && jazz && plan && (
        <Proposal beat={selected} plan={plan} chords={shown} keys={chart.keys} beats={beats} bars={bars} kept={kept} picks={picks}
          onGo={select} onChoose={(jazzKept, jazzPicks) => edit({ jazzKept, jazzPicks })} onClose={() => setSelected(null)} />
      )}
      {selected !== null && !jazz && (
        <Editor key={`${selected} ${transpose}`} songId={song.id} transpose={transpose} beats={beats.length} beat={selected} chords={chart.chords} keys={chart.keys}
          opensBar={bars.some((b) => b.first === selected)}
          onKey={(changed) => edit({ keys: putKey(chart.keys, selected, changed) })}
          onChange={(chords) => edit({ chords })}
          onPut={(...added) => edit({ chords: added.reduce(putChord, chart.chords) })}
          onSplit={() => select(selected + 0.5)}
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
