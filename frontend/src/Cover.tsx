import { useState } from "react";
import { coverUrl, type SongSummary } from "./api";
import { steps } from "./library";

const GROUNDS = 4;

const BLOCK = 7;
/** How far a root is from home along the circle of fifths, from -5 to 6, so the chords that are often used together stay close. */
const away = (root: number) => ((root * 7 + 5) % 12) - 5;

/** The picture of a song. Without one, its own harmony is drawn from start to end: the home chord on the middle line, and the others as far from it as they are related. */
export function Cover({ song, picture }: { song: SongSummary; picture?: string }) {
  const [broken, setBroken] = useState("");
  const source = picture ?? (song.cover ? coverUrl(song.id, song.cover) : "");
  if (source && source !== broken) return <img className="cover" src={source} alt="" loading="lazy" onError={() => setBroken(source)} />;
  const width = 100 / song.shape.length;
  return (
    <svg className={`cover drawn ground-${parseInt(song.id.slice(-4), 16) % GROUNDS}`} viewBox="0 0 100 100" aria-hidden="true">
      {steps(song.shape).map(({ at, long, root }) => (
        <rect key={at} className={root === 0 ? "home-chord" : undefined} x={at * width} y={50 - BLOCK / 2 - away(root) * BLOCK} width={long * width} height={BLOCK} />
      ))}
    </svg>
  );
}
