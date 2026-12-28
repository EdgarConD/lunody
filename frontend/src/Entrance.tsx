import { useEffect, useRef, type ReactNode } from "react";
import { LONG, type Act } from "./acts";
import { Ear, Face } from "./Bunny";
import { RANK, useTurn } from "./turn";

/* The rabbit is only its face, here too. What it cannot wear on it goes around: the microphone, the glove, the light. All is drawn around the head of the logo, in its box of 64 by 64. */

/** The head, with what it wears. */
const Head = ({ children, behind }: { children?: ReactNode; behind?: ReactNode }) => (
  <g className="head">
    {behind}
    <Ear side="left" /><Ear side="right" />
    <ellipse className="fur" cx="32" cy="45" rx="18" ry="15" />
    <Face />
    {children}
  </g>
);

const Moon = ({ className = "" }) => <circle className={`moon ${className}`} cx="32" cy="32" r="39" />;

const Sparkle = ({ x, y, size = 5, className = "" }: { x: number; y: number; size?: number; className?: string }) => (
  <path className={`sparkle pale ${className}`} d={`M${x} ${y - size}Q${x + size * 0.12} ${y - size * 0.12} ${x + size} ${y}Q${x + size * 0.12} ${y + size * 0.12} ${x} ${y + size}Q${x - size * 0.12} ${y + size * 0.12} ${x - size} ${y}Q${x - size * 0.12} ${y - size * 0.12} ${x} ${y - size}Z`} />
);

const MOP = "M12.8 48Q10.5 27.5 32 26.8Q53.5 27.5 51.2 48Q49.6 43.6 46.6 40.2Q39 41 32 38.4Q25 41 17.4 40.2Q14.4 43.6 12.8 48Z";
const LONG_HAIR = "M10.6 58.5Q8 27.5 32 26.8Q56 27.5 53.4 58.5Q49.4 58 48.4 54Q50 44 45.6 38.4Q38 38.6 32 33.4Q26 38.6 18.4 38.4Q14 44 15.6 54Q14.6 58 10.6 58.5Z";
const BEARD = "M15.2 48Q18.5 53 24.6 52.4Q27 47.4 32 47.4Q37 47.4 39.4 52.4Q45.5 53 48.8 48Q48 62 32 62.6Q16 62 15.2 48ZM29.2 50.6Q32 53.6 34.8 50.6Z";

/** Who goes over the crossing, from the last one to the first: the third from the front has no shoes. */
const FOUR: { hair: string; color: string; beard?: boolean; round?: boolean; barefoot?: boolean }[] = [
  { hair: LONG_HAIR, color: "dark", beard: true },
  { hair: MOP, color: "dark", barefoot: true },
  { hair: MOP, color: "brown", beard: true },
  { hair: LONG_HAIR, color: "brown", beard: true, round: true },
];

const STAGE: Record<Act, ReactNode> = {
  glasses: (
    <>
      <Moon />
      <g className="comes">
        <Head>
          <g className="falls">
            <path className="dark edged" d="M15 37.2H49L48.4 41Q47.6 49 40.6 49Q34.6 49 33.6 41.6H30.4Q29.4 49 23.4 49Q16.4 49 15.6 41Z" />
            <path className="shine" d="M20 45.2L25 39.6M37.6 45.2L42.6 39.6" />
          </g>
        </Head>
      </g>
      <Sparkle x={49} y={36} size={6} />
    </>
  ),
  // The yellow jacket with its buckles, as big as the moon, and a microphone on half a stand.
  queen: (
    <>
      <g className="comes">
        <Moon className="yellow" />
        <path className="thread" d="M32 60V71" />
        {[18, 32, 46].map((y) => [-1, 1].map((side) => (
          <g key={`${y} ${side}`} transform={`translate(32 0) scale(${side} 1)`}>
            <path className="dark" d={`M${y === 32 ? 20 : 19} ${y}H${y === 32 ? 38.4 : 36}V${y + 4.6}H19Z`} />
            <rect className="pale edged" x="24.4" y={y - 1.3} width="6.4" height="7.2" rx="1.2" />
            <rect className="yellow" x="26.4" y={y + 0.7} width="2.4" height="3.2" />
          </g>
        )))}
      </g>
      <g className="microphone">
        <rect className="pale edged" x="64.6" y="14" width="2.8" height="50" rx="1.2" />
        <rect className="gray edged" x="63" y="4" width="6" height="13" rx="2" />
        <circle className="gray edged" cx="66" cy="0.5" r="5.2" />
        <path className="shine" d="M63.6 -1L66 -3" />
      </g>
      <g className="comes">
        <Head>
          <path className="dark" d="M14.6 41Q15.4 28.6 32 28.4Q48.6 28.6 49.4 41Q46.8 35.4 41 34Q32 36.4 23 34Q17.2 35.4 14.6 41Z" />
          <path className="dark" d="M22.8 49.4Q26.6 45.2 32 47.2Q37.4 45.2 41.2 49.4Q36.6 50.8 32 49.6Q27.4 50.8 22.8 49.4Z" />
        </Head>
      </g>
      <Sparkle x={66} y={-9} className="second" />
    </>
  ),
  beatles: (
    <>
      <Moon />
      <g className="submarine">
        <path className="yellow edged" d="M4 8.5Q4 0 16 0H40Q54 0 54 8.5Q54 17 40 17H16Q4 17 4 8.5Z" />
        <path className="yellow edged" d="M22 0L24 -7H36L38 0ZM31 -7V-13H36" />
        <path className="orange edged" d="M54 8.5L61 2V15ZM4 14Q28 21 52 14Q48 17 40 17H16Q8 17 4 14Z" />
        {[16, 28, 40].map((x) => <circle key={x} className="pale edged" cx={x} cy="7.5" r="3.4" />)}
      </g>
      <g className="crossing">
        <rect className="gray" x="-600" y="58" width="1264" height="400" />
        {Array.from({ length: 60 }, (_, i) => <path key={i} className="pale" d={`M${-560 + i * 20} 60H${-549 + i * 20}L${-553 + i * 20} 400H${-564 + i * 20}Z`} />)}
      </g>
      <g className="line-of-four">
        {FOUR.map(({ hair, color, beard, round, barefoot }, i) => (
          <g key={i} transform={`translate(${-14 + i * 24} 27) scale(0.62)`}>
            {barefoot
              ? [24, 40].map((x) => (
                <g key={x} className={`footprint pink edged${x > 30 ? " other" : ""}`}>
                  <ellipse cx={x} cy={x > 30 ? 72 : 78} rx="5" ry="2.7" />
                  {[0, 1, 2].map((toe) => <circle key={toe} cx={x + 6.6 - toe * 0.5} cy={(x > 30 ? 72 : 78) - 2.4 + toe * 2.4} r="1.2" />)}
                </g>
              ))
              : <ellipse className="dark" cx="32" cy="75" rx="13" ry="2.6" opacity="0.35" />}
            <g className={`walker${i % 2 ? " other" : ""}`}>
              <Head>
                {beard && <path className={`${color} edged`} fillRule="evenodd" d={BEARD} />}
                <path className={`${color} edged`} d={hair} />
                {round && <g transform="translate(5 0.5)"><circle className="thread" cx="25" cy="43" r="5" /><circle className="thread" cx="38.5" cy="43" r="5" /><path className="thread" d="M30 43H33.5" /></g>}
              </Head>
            </g>
          </g>
        ))}
      </g>
    </>
  ),
  jackson: (
    <>
      <Moon />
      {[-2, -1, 0, 1, 2].map((i) => (
        <path key={i} className="tile pale edged" style={{ "--when": `${1.05 + i * 0.12}s` } as React.CSSProperties} d={`M${32 + i * 17 - 7.6} 68H${32 + i * 17 + 7.6}L${32 + i * 19 + 8.6} 77H${32 + i * 19 - 8.6}Z`} />
      ))}
      <g className="slides">
        <g className="comes">
          <Head>
            <path className="dark" d="M15.4 47Q12.4 37 17 33H47Q51.6 37 48.6 47Q46.6 45.6 46.4 41.4Q44 38.6 42 38.4H22Q20 38.6 17.6 41.4Q17.4 45.6 15.4 47ZM25 38Q22.4 41 24.6 43.4Q25 40.4 28 38Z" />
            <g className="falls">
              <path className="dark edged" d="M19.6 34L21.6 18.5Q26.6 14.6 32 18.4Q37.4 14.6 42.4 18.5L44.4 34Z" />
              <path className="pale" d="M20.1 30.6L20.7 26Q32 29 43.3 26L43.9 30.6Q32 33.6 20.1 30.6Z" />
              <path className="dark edged" d="M7.5 32.5Q32 39.5 56.5 32.5Q52 41 32 41Q12 41 7.5 32.5Z" />
            </g>
          </Head>
        </g>
        <g className="glove">
          <g transform="translate(-1 43) rotate(20)">
            <path className="pale edged" d="M-5.5 14V3Q-5.5 0.6 -3.6 0.6V-8Q-3.6 -10 -1.7 -10Q0.2 -10 0.2 -8V-10.5Q0.2 -12.5 2.1 -12.5Q4 -12.5 4 -10.5V-8.6Q4 -10.4 5.8 -10.4Q7.6 -10.4 7.6 -8.4V3.4L10.6 0.4Q12.4 -1 13.6 0.4Q14.6 1.8 13.2 3.4L7.4 10.4V14Z" />
            <path className="pale edged" d="M-6.4 14H8.4V18.4H-6.4Z" />
            {[[-2, 4], [2, 1], [5, 5], [0, 8], [4, 10], [-3, 11], [2.2, -5], [-1.8, -4], [6, -3]].map(([x, y]) => <circle key={`${x} ${y}`} className="gray" cx={x} cy={y} r="0.75" />)}
          </g>
        </g>
        <Sparkle x={3} y={24} />
        <Sparkle x={14} y={44} size={4} className="second" />
        <Sparkle x={-3} y={44} size={4} className="third" />
      </g>
    </>
  ),
  elvis: (
    <>
      <Moon />
      <g className="microphone">
        <rect className="gray edged" x="-1.5" y="18" width="3" height="60" rx="1.4" />
        <rect className="pale edged" x="-6" y="-2" width="12" height="19" rx="5.6" />
        <path className="thread" d="M-6 5H6M-6 10H6M-2 -1.4V16.4M2 -1.4V16.4" />
      </g>
      <g className="comes">
        {/* The high collar of the white suit, with its stones. */}
        {[-1, 1].map((side) => (
          <g key={side} transform={`translate(32 0) scale(${side} 1)`}>
            <path className="pale edged" d="M0 66L7 55L27 34.5Q33.5 50 25 70.5Q12 75 0 66Z" />
            <path className="yellow" d="M25.8 38.6Q30 51 23.6 67.6L20.8 68.2Q27 52 23.4 41Z" />
            {[["red", 24, 46], ["blue", 24.6, 53], ["green", 23, 60]].map(([color, x, y]) => <circle key={color} className={`${color} edged`} cx={x} cy={y} r="2.1" />)}
            <circle className="red" cx="13" cy="64.5" r="1.7" /><circle className="blue" cx="18" cy="60.6" r="1.7" />
          </g>
        ))}
        <Head>
          <path className="dark edged" d="M13.6 52Q10.6 34 18.6 29.6Q14.6 18.5 28 16.6Q45 14.2 50.4 24.4Q54.6 32.6 50.4 52Q46.6 50.6 47 44Q47.4 38.6 45.6 36.6Q37.4 39 31 33.6Q24.4 38.6 18.4 36.8Q16.6 38.6 17 44Q17.4 50.6 13.6 52Z" />
          <path className="shine" d="M23 24.4Q30 18.6 41 22.4M28 29Q35 25 43.6 28.4" />
          <path className="thread" d="M28 50.4Q33 52.4 37.4 47.6M21.6 38.8L28 39.6" />
        </Head>
      </g>
      <Sparkle x={57} y={44} />
      <Sparkle x={8} y={57} size={4} className="second" />
      <Sparkle x={56} y={62} size={4} className="third" />
    </>
  ),
  floyd: (
    <>
      <g className="works">
        <path className="gray" d="M-600 400V68H-34V64H-10V68H74V64H98V68H664V400Z" />
        <path className="chimney" d="M-32 63L-31 36H-26L-25 63ZM-19 63L-18 36H-13L-12 63ZM76 63L77 36H82L83 63ZM89 63L90 36H95L96 63Z" />
      </g>
      <path className="beam" pathLength="1" d="M-700 214L7 34" />
      <g className="rainbow">
        {["red", "orange", "yellow", "green", "blue", "violet"].map((color, i) => (
          <path key={color} className={color} d={`M57 ${30.4 + i * 1.3}L760 ${70 + i * 30}V${100.6 + i * 30}L57 ${31.75 + i * 1.3}Z`} />
        ))}
      </g>
      <g className="pig">
        <path className="string" d="M57 2Q60 30 79 62" />
        <path className="pink edged" d="M45 -1V5H49V0ZM65 0V5H69V-1Z" />
        <ellipse className="pink edged" cx="57" cy="-7" rx="16" ry="9.4" />
        <path className="pink edged" d="M45 -14L43 -20L50.4 -15.6ZM73 -8Q77.4 -8 76 -12" />
        <ellipse className="pink edged" cx="41.6" cy="-6" rx="3" ry="3.8" />
        <circle className="dark" cx="47.4" cy="-9.4" r="1.1" /><circle className="dark" cx="41" cy="-6.8" r="0.6" /><circle className="dark" cx="41" cy="-4.8" r="0.6" />
      </g>
      <g className="comes">
        <path className="prism" d="M32 -13L78 68H-14Z" />
        <Head />
      </g>
    </>
  ),
};

/** The face of the rabbit, and what it brings for the song. */
function Performer({ act }: { act: Act }) {
  const drawing = useRef<SVGSVGElement>(null);
  useTurn(RANK.entrance, drawing);
  return <svg ref={drawing} className="bunny performer" viewBox="-18 -21 100 100">{STAGE[act]}</svg>;
}

export interface Opening { act: Act; /** Where the song was in the library: the change starts there. */ x: number; y: number }

/** From the library to a song: the night closes over the page, the rabbit does its act before the moon, and takes the night up with it. Touching anything ends it. */
export function Entrance({ act, x, y, done }: Opening & { done: () => void }) {
  useEffect(() => {
    const end = setTimeout(done, LONG[act]);
    window.addEventListener("keydown", done);
    return () => {
      clearTimeout(end);
      window.removeEventListener("keydown", done);
    };
  }, [act, done]);
  return (
    <div className={`entrance ${act}`} aria-hidden="true" onPointerDown={done} style={{ "--x": `${x}px`, "--y": `${y}px`, "--long": `${LONG[act]}ms` } as React.CSSProperties}>
      <div className="night"><Performer act={act} /></div>
    </div>
  );
}
