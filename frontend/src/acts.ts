/** What the big rabbit wears, and does, on the way from the library to a song. */
export type Act = "glasses" | "queen" | "beatles" | "jackson" | "elvis" | "floyd";

/** Who has an act of their own. `alone` are names that are also a word or part of another name, so they count only when nothing else is with them. */
const ARTISTS: { name: string; act: Act; alone?: boolean }[] = [
  { name: "queen", act: "queen", alone: true },
  { name: "beatles", act: "beatles" },
  { name: "michael jackson", act: "jackson" },
  { name: "pink floyd", act: "floyd" },
  { name: "elvis presley", act: "elvis" },
  { name: "elvis", act: "elvis", alone: true },
];

/** Milliseconds each act takes, the change of page included. style.css has the same ones divided in steps. */
export const LONG: Record<Act, number> = { glasses: 1300, queen: 1900, beatles: 1900, jackson: 1900, elvis: 1900, floyd: 1900 };

const plain = (text: string) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/_/g, " ");

/** The pieces of a title such as "Queen - Somebody to Love (Official Video)", each on its own. */
const pieces = (text: string) => plain(text).split(/[-–—|:;,()[\]/&+"“”«»]|\s(?:feat|ft)\b\.?/).map((one) => one.replace(/[^\p{L}\p{N}]+/gu, " ").trim());

/** What the channels and the files put around a name. */
const bare = (piece: string) => piece.replace(/^\d+ /, "").replace(/^the ?/, "").replace(/( ?(official|oficial|vevo|topic|band))+$/, "");

/** The act for a song, by whoever its artist or its title names. */
export function actFor(title: string, artist: string | null | undefined): Act {
  const all = [...pieces(artist ?? ""), ...pieces(title)].map(bare);
  const found = ARTISTS.find(({ name, alone }) => all.some((piece) => {
    if (piece === name || piece === name.replace(" ", "")) return true;
    return !alone && ` ${piece} `.includes(` ${name} `);
  }));
  return found?.act ?? "glasses";
}
