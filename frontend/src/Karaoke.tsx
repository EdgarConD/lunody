import { memo, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { LyricsState, Wave } from "./LyricsRow";
import { Missing } from "./Looks";
import { chordsOver, counted, lineAt, voiceAfter, widthOf, wordAt, type Change, type Line } from "./lyrics";
import { keyAt, lastAtOrBefore, sungName, type KeyChange } from "./music";
import type { Player } from "./player";
import { Singer } from "./singer";
import type { LyricsDesk } from "./useLyrics";
import { HEARING, Lane, Sung, type Hearing, type NamedNote } from "./Voice";

const PACE = 9;
const SOON = 0.3; // seconds after a line before the next one goes up, so it can be read before it is sung
const ENOUGH = 60; // looks before saying how much was in tune

interface Props {
  desk: LyricsDesk; player: Player | null; notes: NamedNote[]; hearing: Hearing; hear: () => void; time: number; duration: number; speed: number;
  beats: number[]; keys: KeyChange[]; changes: Change[]; onSeek: (time: number) => void;
}

/** Above, the notes of the singer and the line of whoever sings along; below, the lyrics in large with small chords. */
export function Karaoke({ desk, player, notes, hearing, hear, time, duration, speed, beats, keys, changes, onSeek }: Props) {
  const lines = desk.lyrics?.lines ?? [];
  const ready = lines.length > 0 && desk.lyrics?.status !== "working";
  return (
    <section className={`view karaoke${hearing === "silent" ? " alone" : ""}`} aria-label="Karaoke">
      {hearing === "ready" ? <Stage player={player} notes={notes} time={time} beats={beats} keys={keys} onSeek={onSeek} />
        : hearing !== "silent" && <p className="unheard" role="status">{HEARING[hearing]}{hearing !== "listening" && <button onClick={hear}>{hearing === "later" ? "Sacarlas" : "Reintentar"}</button>}</p>}
      {ready ? <Verses lines={lines} time={time} duration={duration} speed={speed} beats={beats} changes={changes} onSeek={onSeek} />
        : desk.lyrics && (desk.lyrics.status === "none" || (!lines.length && desk.lyrics.status === "ready")) && !desk.error ? (
          <Missing title={desk.lyrics.source === "heard" ? "No se oye letra en esta canción" : "Esta canción no tiene letra todavía"}>
            <p>{desk.lyrics.source === "heard" ? "Si la tiene, puedes pegarla tú." : "El karaoke la necesita. La app puede escribirla al escuchar la voz, o puedes pegar la tuya."}</p>
            <button className="primary" onClick={() => desk.setDialog(desk.lyrics!.source === "heard" ? "write" : "choose")}>{desk.lyrics.source === "heard" ? "Pegar la letra" : "Obtener la letra"}</button>
          </Missing>
        ) : <div className="missing"><LyricsState desk={desk} /></div>}
    </section>
  );
}

/** The microphone, closed when the person leaves. */
function useSinger(player: Player | null, notes: NamedNote[]) {
  const [, draw] = useState(0);
  const [singer] = useState(() => new Singer(() => draw((n) => n + 1)));
  const on = singer.state === "on";
  useEffect(() => {
    if (!on || !player) return;
    let frame = 0;
    const tick = () => {
      singer.listen(player.paused ? null : player.currentTime, notes);
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [on, singer, player, notes]);
  useEffect(() => () => singer.stop(), [singer]);
  return singer;
}

type StageProps = Pick<Props, "player" | "notes" | "time" | "beats" | "keys" | "onSeek">;

function Stage({ player, notes, time, beats, keys, onSeek }: StageProps) {
  const singer = useSinger(player, notes);
  const { state, note, total, hits, problem } = singer;
  const key = keyAt(keys, lastAtOrBefore(beats, time, (t) => t));
  return (
    <div className="stand">
      <div className="side">
        <Sung notes={notes} time={time} />
        {state === "on" && (
          <p className="you">
            <span>Tú{total > ENOUGH && `, a tono ${Math.round((hits / total) * 100)} %`}</span>
            <strong aria-label="Tu nota">{note === null ? "–" : sungName(Math.round(note), undefined, key)}</strong>
          </p>
        )}
        <button className={state === "on" ? "live" : "primary"} disabled={state === "asking"} aria-label={state === "on" ? "Apagar el micrófono" : "Cantar con el micrófono"}
          onClick={() => (state === "on" ? singer.stop() : void singer.start())}>{{ off: "Cantar", asking: "Esperando", on: "Apagar" }[state]}</button>
      </div>
      <Lane notes={notes} time={time} beats={beats} keys={keys} onSeek={onSeek} pace={PACE} span={16} line={singer.line} />
      {problem && <p className="notice" role="alert">{problem}</p>}
    </div>
  );
}

type VersesProps = Pick<Props, "time" | "duration" | "speed" | "beats" | "changes" | "onSeek"> & { lines: Line[] };

function Verses({ lines, time, duration, speed, beats, changes, onSeek }: VersesProps) {
  const area = useRef<HTMLDivElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState("");
  const at = lineAt(lines, time, SOON);
  const line = lines[at];
  const word = wordAt(line, time);
  const over = useMemo(() => lines.map((one, i) => chordsOver(one, lines[i + 1]?.[0][0] ?? duration, changes)), [lines, changes, duration]);
  const voice = voiceAfter(lines, time, duration);
  const count = voice === null ? -1 : counted(beats, voice, time);

  useEffect(() => {
    const watch = new ResizeObserver(([entry]) => setSize(`${entry.contentRect.width} ${entry.contentRect.height}`));
    watch.observe(area.current!);
    return () => watch.disconnect();
  }, []);
  useLayoutEffect(() => {
    const verse = list.current!.children[at] as HTMLElement;
    list.current!.style.transform = `translateY(${-verse.offsetTop}px)`;
  }, [at, size, over]);

  return (
    <div className="verses" ref={area}>
      {voice !== null && voice !== Infinity && (
        <p className="enters">
          <Wave beats={beats} time={time} count={count} />
          <span>{count < 0 ? `Entras en ${Math.ceil((voice - time) / speed)} s` : "Prepárate"}</span>
        </p>
      )}
      <div ref={list}>
        {lines.map((one, i) => (
          <Verse key={i} line={one} over={over[i].over} after={over[i].after} place={i === at ? "now" : i === at + 1 ? "next" : i < at ? "past" : "later"}
            sung={i !== at ? 0 : word >= 0 ? word : one.filter((w) => w[1] <= time).length}
            part={i === at && word >= 0 ? (time - line[word][0]) / Math.max(0.05, line[word][1] - line[word][0]) : 0} onSeek={onSeek} />
        ))}
      </div>
    </div>
  );
}

interface VerseProps { line: Line; over: string[][]; after: string[]; place: "past" | "now" | "next" | "later"; sung: number; part: number; onSeek: (time: number) => void }

/** `sung` is how many words are over, and `part` how much of the next one is. */
const Verse = memo(function Verse({ line, over, after, place, sung, part, onSeek }: VerseProps) {
  return (
    <button className={`verse ${place}`} tabIndex={place === "past" ? -1 : 0} onClick={() => onSeek(line[0][0])} style={{ "--letters": widthOf(line) } as React.CSSProperties}>
      {line.map(([, , text], i) => (
        <span key={i}><b className={i + 1 < line.length && !over[i + 1].length ? "loose" : ""}>{over[i].join(" ")}</b><em style={{ "--sung": i < sung ? 1 : i === sung ? part : 0 } as React.CSSProperties}>{text}</em></span>
      ))}
      {after.length > 0 && <span><b>{after.join(" ")}</b><em>{"\u00a0"}</em></span>}
    </button>
  );
});
