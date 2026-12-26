import { memo, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { Wave } from "./LyricsRow";
import { chordsOver, counted, lineAt, voiceAfter, widthOf, wordAt, type Change, type Line } from "./lyrics";
import { tr } from "./translate";

const SOON = 0.3; // seconds after a line before the next one goes up, so it can be read before it is sung

interface Props { lines: Line[]; time: number; duration: number; speed: number; beats: number[]; changes: Change[]; onSeek: (time: number) => void }

/** The lyrics in large, a whole line at a time, filled as they are sung and with small chords over the words. */
export function Verses({ lines, time, duration, speed, beats, changes, onSeek }: Props) {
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
          <span>{count < 0 ? tr("Entras en {n} s", { n: Math.ceil((voice - time) / speed) }) : tr("Prepárate")}</span>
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
