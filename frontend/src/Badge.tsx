import type { Kind, State } from "./work";

const DRAWINGS: Record<Kind, string> = {
  chords: "M15.6 19V3", // three notes at once, on one stem
  voice: "M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7",
  lyrics: "M4 4h16v12h-9l-4 4v-4H4zM8 8.2h8M8 11.8h5",
};

export const Drawing = ({ kind }: { kind: Kind }) => (
  <svg viewBox="0 0 24 24" aria-hidden="true"><path d={DRAWINGS[kind]} />{kind === "chords" && <>{[6, 12.5, 19].map((y) => <ellipse key={y} cx="11.6" cy={y} rx="4" ry="2.2" />)}</>}</svg>
);

/** The mark of what the app gets out of a song. Filled when it is there. */
export const Badge = ({ kind, state }: { kind: Kind; state: State }) => (
  <span className={`badge ${state}`} aria-hidden="true">
    <Drawing kind={kind} />
  </span>
);
