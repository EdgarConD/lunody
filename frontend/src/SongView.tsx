import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { Conflict, getExport, getMelody, getMidi, getOptions, mediaUrl } from "./api";
import { Drawing } from "./Badge";
import { Diagrams, INSTRUMENTS, savedInstrument, type Instrument } from "./Diagrams";
import { Editor } from "./Editor";
import { clock } from "./Home";
import { barsFrom, barsOf, chordName, chosen, editsFor, jazzChords, keyAt, keyName, lastAtOrBefore, movePlan, placesIn, putChord, putKey, same, secondsAt, starred, type Chord, type Song, type SungNote } from "./music";
import { savedChoice } from "./library";
import { BARS, Icon, LOOKS, LYRIC_SIZES, Option, PLACES, Segments, type Bars, type Look, type LyricSize, type Place } from "./Looks";
import { lineAt, wordAt, type Line } from "./lyrics";
import { LyricsDialogs, LyricsAlways, LyricsLine, LyricsOption, LyricsRow } from "./LyricsRow";
import { ExportChoice, type Format } from "./ExportChoice";
import { KeyMenu } from "./KeyMenu";
import { Analysis, Legend, LevelChoice, Proposal } from "./Jazz";
import { Menu } from "./Menu";
import { Sheet } from "./Sheet";
import { Sign } from "./Sign";
import { useFold, useRise } from "./motion";
import { Player } from "./player";
import { follow, playChord, setChordLevel, setRecordingLevel, setSound, wake } from "./sound";
import { SOUNDS, type Sound } from "./sounds";
import { Failed, Report } from "./Report";
import { joined, tr } from "./translate";
import { useChart } from "./useChart";
import { useLyrics, useSwitch } from "./useLyrics";
import { usePlan } from "./usePlan";
import { useNamed, Voice, type Hearing } from "./Voice";
import { VoiceView } from "./VoiceView";

const NO_LINES: Line[] = [];
const SPEEDS = [0.5, 0.6, 0.7, 0.8, 0.9, 1];
/** How loud the recording and the chords sound, from 0 to 1, the same in both versions. Kept on each device. */
interface Levels { song: number; chords: number }
const LEVELS: Levels = { song: 0.5, chords: 0.6 };

function savedLevels(): Levels {
  try {
    return { ...LEVELS, ...JSON.parse(localStorage.getItem("volume") ?? "null") };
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

/** What plays the chords. Kept on each device. */
function savedSound(): Sound {
  try {
    const found = localStorage.getItem("chordSound");
    return found && Object.hasOwn(SOUNDS, found) ? (found as Sound) : "piano";
  } catch {
    return "piano";
  }
}

const NO_SOUND = "No se pudo cargar el sonido de los acordes, así que siguen con el de antes. Comprueba que Lunody siga abierto y vuelve a elegirlo en Opciones.";

function savedVoice(): boolean {
  try {
    return localStorage.getItem("voice") !== "off";
  } catch {
    return true;
  }
}

function remember(name: string, value: string) {
  try { localStorage.setItem(name, value); } catch { /* private browsing: not remembered */ }
}

export function SongView({ song, reload }: { song: Song; reload: () => void }) {
  const { chart, edit, undo, canUndo, status, problem: unsaved, flush, offered, recover, discard } = useChart(song, reload);
  const [player, setPlayer] = useState<Player | null>(null);
  const picture = useRef<HTMLVideoElement>(null);
  const [pictured, setPictured] = useState(song.video);
  const [time, setTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [asked, setLoop] = useState<{ from: number; to: number } | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [title, setTitle] = useState<string | null>(null);
  const [jazz, setJazz] = useState(false);
  const [analysing, setAnalysing] = useState(false);
  const { found, problem: noPlan, enter } = usePlan(song.id, chart, jazz, status === "saved");
  const [heard, setMelody] = useState<SungNote[] | null>(null);
  const [unheard, setUnheard] = useState(""); // why the voice could not be listened to
  const [report, setReport] = useState<string | null>(null);
  const [showVoice, setShowVoice] = useState(savedVoice);
  const [listens, setListens] = useState(song.voiceLater ? 0 : 1); // how many times the notes of the voice were asked for
  const [look, setLook] = useState(() => savedChoice<Look>("look", LOOKS, "chords"));
  const [show, setShow] = useState(() => savedChoice<Bars>("bars", BARS, "name"));
  const [place, setPlace] = useState(() => savedChoice<Place>("lyricsPlace", PLACES, "bars"));
  const [size, setSize] = useState(() => savedChoice<LyricSize>("lyricsSize", LYRIC_SIZES, "small"));
  const [bare, setBare] = useState(false);
  const [guide, setGuide] = useSwitch("guideVoice", true);
  const lyrics = useLyrics(song.id);
  const [printLyrics, setPrintLyrics] = useSwitch("printLyrics", false);
  const [instrument, setInstrument] = useState<Instrument>(() => (show === "name" ? savedInstrument() : show));
  const [levels, setLevels] = useState(savedLevels);
  const withChords = levels.chords > 0;
  const [early, setEarly] = useState(savedEarly);
  const [sound, choose] = useState(savedSound);

  const { beats, duration } = song;
  const nameOf = (chord: Chord) => chordName(chord, keyAt(chart.keys, chord.beat));
  const bars = useMemo(() => barsOf({ ...chart, beats }), [chart, beats]);
  // With more beats in each bar there are fewer bars, and the section can be past the last one.
  const loop = useMemo(() => asked && { from: Math.min(asked.from, bars.length - 1), to: Math.min(asked.to, bars.length - 1) }, [asked, bars.length]);
  const { jazzKept: kept, jazzPicks: picks, jazzEdits: edits, transpose } = chart;
  // The plan comes in the key the song had when it was asked for, and the voice in the one of the recording.
  const plan = useMemo(() => found && movePlan(found, transpose - found.transpose), [found, transpose]);
  const melody = useMemo(() => (heard && transpose ? heard.map((n) => ({ ...n, note: n.note + transpose })) : heard), [heard, transpose]);
  const shown = useMemo(() => (jazz && plan ? jazzChords(plan, kept, picks, edits) : chart.chords), [jazz, plan, kept, picks, edits, chart.chords]);
  const used = useMemo(() => (jazz && plan ? plan.changes.flatMap((c) => (kept.includes(c.beat) ? [] : chosen(c, picks) ?? [])) : []), [jazz, plan, kept, picks]);
  const changed = useMemo(() => {
    if (!jazz || !plan) return new Set<number>();
    const beats = new Set(used.flatMap((c) => c.chords.map((one) => one.beat)));
    for (const { beat, chord } of edits) {
      const original = plan.base[lastAtOrBefore(plan.base, beat, (c) => c.beat)];
      if (chord && !same(chord, original)) beats.add(beat);
      else beats.delete(beat);
    }
    return beats;
  }, [jazz, plan, used, edits]);
  // How a chord the person wrote sits with the voice is for them to judge.
  const clashing = useMemo(() => new Set(used.flatMap((c) => c.clash?.beats ?? []).filter((b) => !edits.some((e) => e.beat === b))), [used, edits]);
  const ideas = useMemo(() => (jazz && plan ? starred(plan, bars, picks, edits) : []), [jazz, plan, bars, picks, edits]);
  const onset = useCallback((b: number) => secondsAt(beats, b, duration), [beats, duration]);
  const halves = useMemo(() => new Set(shown.map((c) => c.beat).filter((b) => b % 1 !== 0)), [shown]);
  const whole = lastAtOrBefore(beats, time + 0.02, (t) => t);
  const beat = halves.has(whole + 0.5) && time + 0.02 >= onset(whole + 0.5) ? whole + 0.5 : whole;
  const changes = useMemo(() => shown.map((c) => ({ start: onset(c.beat), name: chordName(c, keyAt(chart.keys, c.beat)) })), [shown, onset, chart.keys]);
  const position = lastAtOrBefore(shown, beat, (c) => c.beat);
  const current: Chord | undefined = shown[position]?.beat <= beat ? shown[position] : undefined;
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
    opened.onError = (why) => setError(why || tr("No se pudo cargar el audio de esta canción. Comprueba que Lunody siga abierto y vuelve a pulsar Reproducir."));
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
  }, [player, playing, speed, pictured, look]);

  useEffect(() => { if (player) player.playbackRate = speed; }, [player, speed]);
  useEffect(() => { if (player) player.semitones = transpose; }, [player, transpose]);
  useEffect(() => { if (player) player.withVoice = guide || look !== "voice"; }, [player, guide, look]);
  useEffect(() => {
    setChordLevel(levels.chords);
    setRecordingLevel(levels.song);
  }, [levels.song, levels.chords]);

  useEffect(() => { setSound(savedSound()).catch(() => setError(tr(NO_SOUND))); }, []);

  // Get them ready, so they are there when a chord is touched. The editor reports any failure.
  useEffect(() => { getOptions(song.id, 0, 1).catch(() => undefined); }, [song.id]);

  // The melody is written in the key and the chords of the chart, so it follows the corrections too, once they are stored.
  const saved = status === "saved";
  useEffect(() => {
    if (!(showVoice || look !== "chords") || !saved || !listens) return;
    const stop = new AbortController();
    getMelody(song.id, stop.signal).then((found) => { if (!stop.signal.aborted) { setMelody(found); setUnheard(""); } }, (reason: Error) => {
      if (stop.signal.aborted) return;
      if (reason instanceof Conflict) setListens(0); // someone cancelled it: there is a button to ask for it again
      else setUnheard(reason.message);
    });
    return () => stop.abort();
  }, [showVoice, look, saved, listens, song.id, chart.chords, chart.keys]);
  const hear = useCallback(() => {
    setUnheard("");
    setListens((n) => n + 1);
  }, []);
  const named = useNamed(melody, beats, chart.chords, chart.keys);
  const hearing: Hearing = named.length ? "ready" : unheard ? "failed" : melody ? "silent" : listens ? "listening" : "later";

  const lines = useMemo(() => (lyrics.shown && lyrics.lyrics?.lines) || [], [lyrics.shown, lyrics.lyrics]);
  const verse = lines[lineAt(lines, time)];
  const word = verse ? verse[wordAt(verse, time)]?.[0] ?? null : null;

  useEffect(() => {
    if (!player || !playing || !withChords) return;
    // In a repeated section nothing past its end may sound.
    const last = loop ? beats[bars[Math.max(loop.from, loop.to)]?.last] ?? duration : duration;
    const timed = shown.map((chord, i) => ({ chord, start: onset(chord.beat), end: Math.min(last, i + 1 < shown.length ? onset(shown[i + 1].beat) : duration) }));
    return follow(player, timed.filter((c) => c.start < last - 0.02), early / 1000);
  }, [player, playing, withChords, shown, beats, onset, bars, loop, duration, early]);

  const showJazz = (on: boolean) => {
    if (on) enter();
    if (on === jazz) return;
    setJazz(on);
    setSelected(null);
  };

  const writeJazz = (next: Chord[]) => {
    if (plan) edit({ jazzEdits: editsFor(edits, jazzChords(plan, kept, picks), shown, next) });
  };

  const setLevel = (which: keyof Levels, value: number) => {
    const next = { ...levels, [which]: value };
    setLevels(next);
    remember("volume", JSON.stringify(next));
  };

  /** While the song is stopped, one chord lets the new sound be heard. */
  const chooseSound = (next: Sound) => {
    choose(next);
    remember("chordSound", next);
    setError("");
    wake(); // now, because after loading it no longer comes from a click
    setSound(next).then(() => { if (player?.paused) playChord(current ?? shown[0] ?? { root: 0, quality: "maj7", bass: null }); }, () => setError(tr(NO_SOUND)));
  };

  const chooseBars = (next: Bars) => {
    setShow(next);
    remember("bars", next);
  };

  /** The two views have the same one. In the sheet it stays where it was, above or in the bars. */
  const chooseInstrument = (next: Instrument) => {
    setInstrument(next);
    remember("diagram", next);
    if (show !== "name") chooseBars(next === "none" ? "name" : next);
  };

  const placeDiagram = (next: Place) => { if (instrument !== "none") chooseBars(next === "bars" ? instrument : "name"); };

  const showLyrics = <T extends string>(next: T | "none", name: string, choose: (next: T) => void) => {
    lyrics.setShown(next !== "none");
    if (next === "none") return;
    choose(next);
    remember(name, next);
  };

  const chooseLook = (next: Look) => {
    setLook(next);
    remember("look", next);
    setSelected(null);
  };

  // The sheet keeps clear of the header, which changes with what is shown in it.
  const page = useRef<HTMLDivElement>(null);
  const stage = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    const watch = new ResizeObserver(() => page.current?.style.setProperty("--header", `${stage.current!.offsetHeight}px`));
    watch.observe(stage.current!);
    return () => watch.disconnect();
  }, []);
  const menu = useRef<HTMLDivElement>(null);
  useFold(menu, bare);
  useRise(page, selected !== null);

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
    if (player?.paused && look === "chords") setSelected(to); // while the song plays, a click only jumps
  }, [onset, seek, player, look]);

  /** To a chord of the sheet, from any view. */
  const open = (to: number) => {
    if (look !== "chords") chooseLook("chords");
    seek(onset(to));
    if (player?.paused) setSelected(to);
  };

  /** Go to a moment of the song. While a chord is open, the panel follows to the one that sounds there. */
  const visit = useCallback((to: number) => {
    seek(to);
    if (player?.paused) setSelected((open) => (open === null ? null : lastAtOrBefore(beats, to + 0.02, (t) => t)));
  }, [seek, player, beats]);

  const nextDoubt = () => {
    player?.pause();
    const rest = chart.chords.filter((c) => c.doubtful && c.beat !== selected);
    const found = rest.find((c) => c.beat > (selected ?? -1)) ?? rest[0];
    if (found) open(found.beat);
  };

  // A button that was clicked keeps the focus, but what the space bar means then is to play, not to press it again. Whoever got to it with the keyboard does want to press it.
  const clicked = useRef<Element | null>(null);
  useEffect(() => {
    const click = (event: PointerEvent) => { clicked.current = (event.target as Element).closest("button"); };
    window.addEventListener("pointerdown", click);
    return () => window.removeEventListener("pointerdown", click);
  }, []);

  useEffect(() => {
    const press = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (event.key === "Tab") clicked.current = null;
      if (target.closest("dialog")) return;
      const typing = target.matches("input:not([type=range]):not([type=checkbox])");
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z" && !typing) {
        event.preventDefault();
        undo();
      } else if (event.key === "Escape") {
        setSelected(null);
        setBare(false);
      }
      else if (typing || event.ctrlKey || event.metaKey || event.altKey) return;
      else if (event.key === " " && (target === clicked.current || target.matches("input[type=range]") || !target.matches("button, a, select, input, summary"))) {
        event.preventDefault();
        if (event.repeat) return;
        if (target === clicked.current) target.blur(); // or it would be pressed on letting go of the key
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

  async function save(format: Format, withLyrics: boolean) {
    setError("");
    try {
      await flush();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(await (format === "midi" ? getMidi(song.id) : getExport(song.id, format, jazz ? "jazz" : "original", withLyrics)));
      const name = tr(format === "midi" ? "voz" : jazz ? (withLyrics ? "acordes jazz y letra" : "acordes jazz") : withLyrics ? "acordes y letra" : "acordes");
      const contents = `${transpose ? tr("{contents} en {key}", { contents: name, key: keyName(chart.keys[0]) }) : name}.${{ pdf: "pdf", text: "txt", midi: "mid" }[format]}`;
      link.download = `${chart.title.replace(/[\\/:*?"<>|]/g, "_")} - ${contents}`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
    } catch (reason) {
      setError((reason as Error).message);
    }
  }

  /** The place with proposals that is open. The rabbit looks out once in each. */
  const preparing = jazz && !plan && !noPlan && (status === "saved" || status === "saving");
  const sheet = look === "chords";
  // With the drawings in the bars, there is no need for another one above.
  const above = sheet && show === "name" && instrument !== "none" ? instrument : null;
  const filmed = pictured && sheet;
  const drawn = instrument !== "none";
  const lined = sheet && place === "above" && lines.length > 0 && lyrics.lyrics?.status === "ready";
  return (
    <div ref={page} className={`song${selected !== null ? " editing" : ""}${sheet ? "" : " whole"}${bare ? " bare" : ""}`}>
      {bare && (
        <div className="floating">
          <button className="play" onClick={toggle} aria-label={tr(playing ? "Pausar" : "Reproducir")}><PlayMark playing={playing} /></button>
          <button onClick={() => setBare(false)} aria-label={tr("Mostrar el menú")} title={tr("Mostrar el menú")}><Chevron to="down" /></button>
        </div>
      )}
      <header ref={stage} className={`stage${sheet ? "" : " slim"}${filmed ? " with-video" : ""}${above ? ` with-diagrams ${above}` : ""}`}>
        <div className="controls" ref={menu}>
          <div className="top">
            <a href="#" className="back" aria-label={tr("Volver a tus canciones")} title={tr("Volver a tus canciones")}><Chevron to="left" /></a>
            <input className="title" aria-label={tr("Título")} value={title ?? chart.title} maxLength={200} onBlur={() => setTitle(null)}
              onChange={(e) => {
                const empty = !e.target.value.trim(); // on the way to another one: the song keeps the one it had until there is something
                setTitle(empty ? e.target.value : null);
                if (!empty) edit({ title: e.target.value });
              }} />
            <span className={`status ${status}`} role="status">
              {preparing ? tr("Preparando jazz") : status === "saved" ? canUndo && tr("Guardado") : tr(status === "saving" ? "Guardando" : "Sin guardar")}
            </span>
            {/* Before the buttons, so it takes room from the title and they stay where they are. */}
            {canUndo && (
              <button className="undo" onClick={undo} aria-label={tr("Deshacer")} title={tr("Deshacer")}>
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5L4 10l5 5M4.5 10H14a5 5 0 0 1 0 10h-3" /></svg>
              </button>
            )}
          </div>
          <div className="transport">
            <button className={`play${waiting ? " waiting" : ""}`} aria-busy={waiting} onClick={toggle} aria-label={tr(playing ? "Pausar" : "Reproducir")}>
              <PlayMark playing={playing} />
            </button>
            <span className="time">{clock(time)}</span>
            <input type="range" aria-label={tr("Posición en la canción")} min={0} max={duration} step={0.1} value={time}
              onChange={(e) => seek(Number(e.target.value))} />
            <span className="time whole-time">{clock(duration)}</span>
            {loop && (
              <span className="loop" role="group" aria-label={tr("Compases que se repiten")}>
                <button onClick={() => setLoop(null)} aria-label={tr("Dejar de repetir")} title={tr("Dejar de repetir")}>
                  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 11V9a3 3 0 0 1 3-3h12M16 3l3 3-3 3M20 13v2a3 3 0 0 1-3 3H5M8 21l-3-3 3-3" /></svg>
                </button>
                {(["from", "to"] as const).map((end) => (
                  <select key={end} aria-label={tr(end === "from" ? "Repetir desde el compás" : "Repetir hasta el compás")} value={loop[end]}
                    onChange={(e) => setLoop({ ...loop, [end]: Number(e.target.value) })}>
                    {bars.map((b, i) => <option key={b.first} value={i}>{b.number}</option>)}
                  </select>
                ))}
              </span>
            )}
          </div>
          <div className="tools">
            <div className={`versions${preparing ? " preparing" : ""}`} role="group" aria-label={tr("Versión")}>
              <button aria-pressed={!jazz} onClick={() => showJazz(false)}>{tr("Original")}</button>
              <button aria-pressed={jazz} onClick={() => showJazz(true)}>{tr("Jazz")}</button>
            </div>
            <KeyMenu keys={chart.keys} by={transpose} onChange={(by) => edit({ transpose: by })} />
            <Menu label={tr("Opciones")} text={<><span>{tr("Opciones")}</span><Sliders /></>} className="options">
              {(close) => (
                <>
                  <section>
                    <h3>{tr("Pantalla")}</h3>
                    <Option name="Vista"><Views look={look} onChange={chooseLook} /></Option>
                    {/* The two views have the same lines, with what they share in the same place. */}
                    <Option name="Diagrama" now={!sheet ? undefined : !drawn ? "oculto" : show === "name" ? "arriba" : "en los compases"}>
                      <Segments label="Diagrama del acorde" options={INSTRUMENTS} icons={{ piano: "piano", guitar: "guitar", none: "hidden" }} value={instrument} onChange={chooseInstrument} />
                      {sheet && <Segments label="Dónde va el diagrama" options={PLACES} icons={AT} value={!drawn ? null : show === "name" ? "above" : "bars"} disabled={!drawn} onChange={placeDiagram} />}
                    </Option>
                    <LyricsOption desk={lyrics} close={close} now={!lyrics.shown ? "oculta" : sheet ? (place === "bars" ? "en los compases" : "arriba") : LYRIC_NOW[size]}>
                      {sheet
                        ? <Segments label="Dónde va la letra" options={{ ...PLACES, none: "Oculta" }} icons={{ ...AT, none: "hidden" }} value={lyrics.shown ? place : "none"} onChange={(next) => showLyrics(next, "lyricsPlace", setPlace)} />
                        : <Segments label="Tamaño de la letra" options={{ ...LYRIC_SIZES, none: "Oculta" }} icons={{ small: "small", large: "large", huge: "huge", none: "hidden" }} value={lyrics.shown ? size : "none"} onChange={(next) => showLyrics(next, "lyricsSize", setSize)} />}
                    </LyricsOption>
                    {sheet ? (
                      <Option name="Notas de la voz" now={showVoice ? "arriba" : "ocultas"}>
                        <Segments label="Notas de la voz" options={{ on: "Arriba", off: "Ocultas" }} icons={{ on: "above", off: "hidden" }} value={showVoice ? "on" : "off"} onChange={(next) => { setShowVoice(next === "on"); remember("voice", next); }} />
                      </Option>
                    ) : (
                      <>
                        <Option name="Cantante"><Segments label="Cantante" options={{ on: "Con voz", off: "Sin voz" }} value={guide ? "on" : "off"} onChange={(next) => setGuide(next === "on")} /></Option>
                        <p className="note">{tr(guide ? "Si vas a cantar, usa audífonos: así el micrófono no oye la canción." : "La primera vez tarda unos segundos, y puede quedar algo de la voz.")}</p>
                      </>
                    )}
                  </section>
                  <section>
                    <h3>{tr("Sonido")}</h3>
                    {([["song", "Música"], ["chords", "Acordes"]] as const).map(([which, name]) => (
                      <Option key={which} name={name}>
                        <input type="range" aria-label={tr("Volumen: {name}", { name: tr(name).toLowerCase() })} min={0} max={1} step={0.05} value={levels[which]}
                          onChange={(e) => setLevel(which, Number(e.target.value))} />
                      </Option>
                    ))}
                    <Option name="Suenan a">
                      <select aria-label={tr("Con qué suenan los acordes")} value={sound} disabled={!withChords} onChange={(e) => chooseSound(e.target.value as Sound)}>
                        {Object.entries(SOUNDS).map(([id, name]) => <option key={id} value={id}>{tr(name)}</option>)}
                      </select>
                    </Option>
                    <Option name="Velocidad">
                      <select aria-label={tr("Velocidad")} value={speed} onChange={(e) => setSpeed(Number(e.target.value))}>
                        {SPEEDS.map((s) => <option key={s} value={s}>{tr("{n} % ({tempo} BPM)", { n: Math.round(s * 100), tempo: Math.round(song.tempo * s) })}</option>)}
                      </select>
                      <button className="only" aria-pressed={loop !== null} aria-label={tr(loop ? "Dejar de repetir" : "Repetir desde este compás")} title={tr(loop ? "Dejar de repetir" : "Repetir desde este compás")} onClick={() => {
                        close();
                        const here = lastAtOrBefore(bars, selected ?? beat, (b) => b.first);
                        setLoop(loop ? null : { from: here, to: Math.min(here + 3, bars.length - 1) });
                      }}><Icon name="repeat" /></button>
                    </Option>
                  </section>
                  {jazz ? (
                    <section>
                      <h3>{tr("Versión jazz")}</h3>
                      <Option name="Nivel"><LevelChoice level={chart.jazzLevel} onChange={(jazzLevel) => edit({ jazzLevel })} /></Option>
                      <Option name="Cambios"><button disabled={!plan} onClick={() => { close(); setAnalysing(true); }}>{tr("Análisis")}</button></Option>
                      <Option name="Marcas"><Legend changed={changed.size} clashing={clashing.size} ideas={ideas.length} /></Option>
                    </section>
                  ) : (
                    <section>
                      <h3>{tr("Acordes")}</h3>
                      <Option name="Dudosos">
                        <button disabled={!doubtful} onClick={() => { close(); nextDoubt(); }}>{doubtful ? <><Sign of="?" /> {tr("Revisar ({n})", { n: doubtful })}</> : tr("No queda ninguno")}</button>
                      </Option>
                      <Option name="Pulsos por compás">
                        <select aria-label={tr("Pulsos por compás")} value={chart.beatsPerBar} onChange={(e) => {
                          const beatsPerBar = Number(e.target.value);
                          const start = chart.bars[0] ?? 0;
                          edit({ beatsPerBar, bars: barsFrom([], start % beatsPerBar, beatsPerBar, beats.length) });
                        }}>
                          {[2, 3, 4, 5, 6, 7].map((n) => <option key={n}>{n}</option>)}
                        </select>
                      </Option>
                    </section>
                  )}
                  <section>
                    <h3>{tr("Exportar")}</h3>
                    <ExportChoice sung={lyrics.lyrics && lyrics.lyrics.lines.length > 0} withLyrics={printLyrics} onLyrics={setPrintLyrics}
                      onSave={(format, withLyrics) => { close(); void save(format, withLyrics); }} />
                  </section>
                  <details className="more-options">
                    <summary>{tr("Más ajustes")}</summary>
                    <div>
                      <Option name="Los acordes entran">
                        <select aria-label={tr("Cuándo entran los acordes")} value={early} disabled={!withChords} onChange={(e) => { setEarly(Number(e.target.value)); remember("chordsEarly", e.target.value); }}>
                          {EARLY.map((ms) => <option key={ms} value={ms}>{ms === 0 ? tr("a tiempo") : tr(ms > 0 ? "{n} ms antes" : "{n} ms después", { n: Math.abs(ms) })}</option>)}
                        </select>
                      </Option>
                      <LyricsAlways desk={lyrics} />
                      <button onClick={() => { close(); setReport(error); }}>{tr("Reportar un problema")}</button>
                    </div>
                  </details>
                </>
              )}
            </Menu>
            <button className="hide" onClick={() => { setSelected(null); setBare(true); }} aria-label={tr("Ocultar el menú")} title={tr("Ocultar el menú")}><Chevron to="up" /></button>
          </div>
        </div>
        {sheet && <div className="chords">
          <strong key={current && nameOf(current)} className="current" aria-label={tr("Acorde actual")} style={{ "--letters": current ? nameOf(current).length : 1, "--beside": next ? nameOf(next).length : 0 } as React.CSSProperties}>{current ? nameOf(current) : " "}</strong>
          <span className="next">{next ? <>{tr("sigue")} <b>{nameOf(next)}</b></> : " "}</span>
        </div>}
        {above && <Diagrams instrument={above} current={current} next={next} keys={chart.keys} />}
        {filmed && <video ref={picture} src={mediaUrl(song.id)} preload="auto" muted playsInline onError={() => setPictured(false)} />}
        {sheet && showVoice && <Voice notes={named} hearing={hearing} hear={hear} time={time} beats={beats} keys={chart.keys} onSeek={visit} />}
        {(sheet || size === "small") && <LyricsRow desk={lyrics} />}
        {lined && <LyricsLine lines={lines} time={time} duration={duration} beats={beats} changes={changes} onSeek={visit} />}
        {error && <Failed text={error} report={setReport} />}
        {unheard && !(jazz && noPlan) && <Failed text={unheard} report={setReport} />}
        {status === "failed" && unsaved && <p className="error" role="alert">{joined(tr("Tus últimos cambios no se han guardado."), unsaved, tr("No cierres esta página: la app sigue intentándolo."))}</p>}
        {jazz && noPlan && <p className="error" role="alert">{noPlan} <button onClick={enter}>{tr("Reintentar")}</button></p>}
        {status === "conflict" && (
          <p className="error" role="alert">
            {tr("Esta canción se corrigió en otro dispositivo. Tus últimos cambios aquí no se guardaron.")}{" "}
            <button onClick={reload}>{tr("Cargar la versión guardada")}</button>
          </p>
        )}
        {offered && status !== "conflict" && (
          <p className="error" role="alert">
            {tr("La última vez quedaron cambios tuyos sin guardar, y la canción cambió después. Si los recuperas, reemplazan lo que ves ahora.")}{" "}
            <button onClick={recover}>{tr("Recuperar mis cambios")}</button>{" "}
            <button onClick={discard}>{tr("Descartarlos")}</button>
          </p>
        )}
      </header>

      {look === "voice" ? (
        <VoiceView player={player} notes={named} hearing={hearing} hear={hear} time={time} duration={duration} speed={speed} beats={beats} keys={chart.keys}
          desk={lyrics} lines={lines} now={word} size={size} changes={changes} current={current} instrument={instrument} onSeek={visit} />
      ) : (
        <Sheet bars={bars} chords={shown} keys={chart.keys} beatsPerBar={chart.beatsPerBar} beat={beat} doubts={!jazz} changed={changed} clashing={clashing} ideas={ideas}
          selected={selected} loop={loop} playing={playing} onSelect={select} show={show} lines={place === "bars" ? lines : NO_LINES} beats={beats} word={word} onSeek={visit} />
      )}
      <LyricsDialogs desk={lyrics} />
      {report !== null && <Report about={report} close={() => setReport(null)} />}

      {selected !== null && (
        <div className="desk">
          {jazz && plan && (
            <Editor key={`jazz ${selected} ${transpose}`} songId={song.id} transpose={transpose} beats={beats.length} beat={selected} chords={shown} keys={chart.keys}
              onChange={writeJazz} onPut={(...added) => writeJazz(added.reduce(putChord, shown))} onSplit={() => select(selected + 0.5)} onClose={() => setSelected(null)}>
              <Proposal beat={selected} plan={plan} chords={shown} keys={chart.keys} beats={beats} bars={bars} kept={kept} picks={picks} edits={edits}
                onGo={select} onChoose={(jazzKept, jazzPicks, jazzEdits) => edit({ jazzKept, jazzPicks, jazzEdits })} />
            </Editor>
          )}
          {!jazz && (
            <Editor key={`${selected} ${transpose}`} songId={song.id} transpose={transpose} beats={beats.length} beat={selected} chords={chart.chords} keys={chart.keys}
              song={{
                opensBar: bars.some((b) => b.first === selected),
                onKey: (changed) => edit({ keys: putKey(chart.keys, selected, changed) }),
                onConfirm: () => {
                  edit({ chords: chart.chords.map((c) => (c.beat === selected ? { ...c, doubtful: false } : c)) });
                  nextDoubt();
                },
                onOpenBar: () => edit({ bars: barsFrom(chart.bars, selected, chart.beatsPerBar, beats.length) }),
              }}
              onChange={(chords) => edit({ chords })}
              onPut={(...added) => edit({ chords: added.reduce(putChord, chart.chords) })}
              onSplit={() => select(selected + 0.5)}
              onClose={() => setSelected(null)} />
          )}
        </div>
      )}
      {analysing && plan && <Analysis plan={plan} level={chart.jazzLevel} onGo={open} close={() => setAnalysing(false)} />}
    </div>
  );
}

const AT = { bars: "bars", above: "above" } as const;
const LYRIC_NOW = { small: "normal", large: "grande", huge: "enorme" } as const;

const Views = ({ look, onChange }: { look: Look; onChange: (look: Look) => void }) => (
  <div className="segments" role="group" aria-label={tr("Vista")}>
    {(Object.keys(LOOKS) as Look[]).map((one) => <button key={one} aria-pressed={one === look} onClick={() => onChange(one)}><Drawing kind={one} />{tr(LOOKS[one])}</button>)}
  </div>
);

const PlayMark = ({ playing }: { playing: boolean }) => (
  <svg key={String(playing)} viewBox="0 0 24 24" aria-hidden="true"><path d={playing ? "M6 4h4v16H6zM14 4h4v16h-4z" : "M7 4l13 8-13 8z"} /></svg>
);

const ARROWS = { left: "M15 4.5L7.5 12l7.5 7.5", up: "M4.5 15.5L12 8l7.5 7.5", down: "M4.5 8.5L12 16l7.5-7.5" };
const Chevron = ({ to }: { to: keyof typeof ARROWS }) => <svg className="chevron" viewBox="0 0 24 24" aria-hidden="true"><path d={ARROWS[to]} /></svg>;
const Sliders = () => <svg className="sliders" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h10M19 7h2M3 17h2M11 17h10M13 4v6h6V4zM5 14v6h6v-6z" /></svg>;
