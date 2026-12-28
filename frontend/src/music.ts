import { tr } from "./translate";

export type Mode = "major" | "minor";
export interface Key { tonic: number; mode: Mode }
/** A key and the beat where it starts. The first one starts at beat 0. */
export interface KeyChange extends Key { beat: number }
/** `beat` can fall halfway, as 74.5, when two chords share a beat. */
export interface Chord { beat: number; root: number | null; quality: string; bass: number | null; doubtful: boolean }
/** The part of a song a person can change. `transpose` is how many semitones the song was moved from the key of its recording. */
export interface Chart { transpose: number; title: string; keys: KeyChange[]; beatsPerBar: number; bars: number[]; chords: Chord[]; jazzKept: number[]; jazzPicks: Choice[]; jazzEdits: JazzEdit[]; jazzLevel: Level }
/** How far the jazz version goes: conservative, jazz or adventurous. */
export type Level = 1 | 2 | 3;
/** The option a person took on a beat, where it is not the recommended one. */
export interface Choice { beat: number; option: string }
/** What a person wrote on a beat of the jazz version, or null where they took its chord out. The original does not change. */
export interface JazzEdit { beat: number; chord: Named | null }
export interface Song extends Chart { id: string; video: boolean; duration: number; tempo: number; beats: number[]; revision: number; /** The notes of the voice were left for later, and nothing has asked for them yet. */ voiceLater: boolean }
/** A note of the voice, in seconds. 69 is A4. */
export interface SungNote { start: number; end: number; note: number }
/** The note at a moment, or the closest one no further than `reach` seconds. */
export function noteNear(notes: SungNote[], time: number, reach: number): SungNote | undefined {
  const distance = (n: SungNote) => Math.max(0, n.start - time, time - n.end);
  const here = lastAtOrBefore(notes, time, (n) => n.start);
  const [closest] = notes.slice(here, here + 2).sort((a, b) => distance(a) - distance(b));
  return closest && distance(closest) <= reach ? closest : undefined;
}
/** What the view of the voice shows from a moment on: `span` semitones up from `floor`. */
export interface Shot { time: number; floor: number; span: number }
/** How the view follows the voice. All that is on screen, from `behind` seconds ago to `ahead` seconds from now, has to fit.
 * It goes back up to `widest` semitones for that, and comes closer again, down to `span`, when the voice moves less. */
export function shotsOf(notes: SungNote[], { span, widest, ahead, behind }: { span: number; widest: number; ahead: number; behind: number }): Shot[] {
  const edge = widest > span ? 1 : 0; // semitones left free over and under the notes
  const shots: Shot[] = [];
  let next = 0;
  for (const time of [...new Set([0, ...notes.flatMap(({ start, end }) => [start - ahead, start, end + behind])])].sort((a, b) => a - b)) {
    while (next < notes.length && notes[next].end <= time - behind) next++;
    const seen = [];
    for (let i = next; i < notes.length && notes[i].start <= time + ahead; i++) seen.push(notes[i]);
    if (!seen.length) continue;
    const now = seen.findLastIndex((n) => n.start <= time);
    let [low, high] = [Infinity, -Infinity];
    // What sounds comes first, then what is near to come, and what has passed is the first to be left out.
    for (const { note } of [...seen.slice(Math.max(0, now)), ...seen.slice(0, Math.max(0, now)).reverse()]) {
      const [lower, higher] = [Math.min(low, note - edge), Math.max(high, note + edge)];
      if (higher - lower > widest) break;
      [low, high] = [lower, higher];
    }
    const before = shots.at(-1);
    // It goes back in whole steps, and does not come closer if it would have to go back again soon: a view that never rests is tiring.
    const room = (from: number, to: number) => Math.min(Math.max(span, widest), span + ZOOM * Math.ceil(Math.max(0, to - from - span) / ZOOM));
    let wide = room(low, high);
    if (before && wide < before.span) {
      const soon = notes.slice(next).filter((n) => n.start <= time + ahead + CALM).map((n) => n.note);
      wide = Math.min(before.span, Math.max(wide, room(Math.min(low, ...soon.map((n) => n - edge)), Math.max(high, ...soon.map((n) => n + edge)))));
    }
    const floor = before && wide === before.span ? Math.max(high - wide, Math.min(low, before.floor)) : (low + high - wide) / 2;
    if (before?.floor !== floor || before.span !== wide) shots.push({ time, floor, span: wide });
  }
  return shots;
}
const ZOOM = 4; // semitones
const CALM = 4; // seconds
/** The first and the fifth note of the key from C2 to C7, where the view of the voice draws its lines. */
export function rulerOf(key: Key): { note: number; name: string }[] {
  return Array.from({ length: 61 }, (_, i) => 36 + i).filter((note) => [0, 7].includes((note - key.tonic + 12) % 12))
    .map((note) => ({ note, name: sungName(note, undefined, key) }));
}
/** One way of writing a place of the jazz version: its chords, up to the beat where they stop, and what to expect from them. `clash` is there when the voice may rub against some. */
export interface Option {
  id: string; level: Level; end: number; chords: Chord[]; why: string; effect: string; limits: string | null; voice?: string; link?: string | null; clash?: { beats: number[]; text: string };
}
/** A place where the harmony can change. The first option is the recommended one, except in an optional place, where it is the original. */
export interface Change { beat: number; end: number; kind: "seventh" | "held" | "cadence" | "passing"; optional?: boolean; options: Option[] }
/** An answer about the song, with the places on the sheet where it happens or could happen, and the first level that offers each. */
export interface Answer { question: string; answer: string; places?: { beat: number; bar: number; name: string; level: Level }[] }
export interface Plan { transpose: number; answers: Answer[]; base: Chord[]; changes: Change[] }
export interface Bar { first: number; last: number; number: number }

const SHARPS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const FLATS = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"];
const MIXED = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"];

/** quality: [symbol, semitones above the root, other ways to type it]. chordmaker/harmony.py repeats this table. */
export const QUALITIES: Record<string, [string, number[], string[]]> = {
  maj: ["", [0, 4, 7], ["maj", "M"]],
  min: ["m", [0, 3, 7], ["min", "-"]],
  "7": ["7", [0, 4, 7, 10], ["dom7"]],
  maj7: ["maj7", [0, 4, 7, 11], ["M7", "Maj7", "Δ", "Δ7"]],
  min7: ["m7", [0, 3, 7, 10], ["min7", "-7"]],
  hdim7: ["m7b5", [0, 3, 6, 10], ["ø", "ø7", "min7b5", "-7b5"]],
  dim: ["dim", [0, 3, 6], ["o", "°"]],
  dim7: ["dim7", [0, 3, 6, 9], ["o7", "°7"]],
  aug: ["aug", [0, 4, 8], ["+"]],
  maj6: ["6", [0, 4, 7, 9], ["maj6"]],
  min6: ["m6", [0, 3, 7, 9], ["min6", "-6"]],
  minmaj7: ["m(maj7)", [0, 3, 7, 11], ["mmaj7", "mM7"]],
  sus2: ["sus2", [0, 2, 7], []],
  sus4: ["sus4", [0, 5, 7], ["sus"]],
  "7sus4": ["7sus4", [0, 5, 7, 10], ["7sus"]],
  "9": ["9", [0, 4, 7, 10, 2], []],
  maj9: ["maj9", [0, 4, 7, 11, 2], ["M9"]],
  min9: ["m9", [0, 3, 7, 10, 2], ["min9", "-9"]],
  add9: ["add9", [0, 4, 7, 2], []],
  "7b9": ["7b9", [0, 4, 7, 10, 1], []],
  "7#9": ["7#9", [0, 4, 7, 10, 3], []],
  "7#5": ["7#5", [0, 4, 8, 10], ["aug7", "+7"]],
  "7#11": ["7#11", [0, 4, 7, 10, 6], []],
  "13": ["13", [0, 4, 7, 10, 9], []],
  min9b5: ["m9b5", [0, 3, 6, 10, 2], ["min9b5", "-9b5", "ø9"]],
  maj7b5: ["maj7b5", [0, 4, 6, 11], ["M7b5", "Maj7b5", "Δ7b5"]],
  "7#5b9": ["7#5b9", [0, 4, 8, 10, 1], ["7b9#5", "aug7b9", "+7b9"]],
  "maj9#5": ["maj9#5", [0, 4, 8, 11, 2], ["M9#5", "Maj9#5", "Δ9#5"]],
  minmaj9: ["m(maj9)", [0, 3, 7, 11, 2], ["mmaj9", "mM9"]],
  min11: ["m11", [0, 3, 7, 10, 5], ["min11", "-11"]],
  "maj7#11": ["maj7#11", [0, 4, 7, 11, 6], ["M7#11", "Maj7#11", "Δ7#11"]],
};

/** Menu order, from the most to the least common. */
export const QUALITY_ORDER = [
  "maj", "min", "7", "maj7", "min7", "hdim7", "maj6", "min6", "sus4", "sus2", "dim", "dim7", "aug",
  "9", "maj9", "min9", "13", "add9", "7sus4", "7b9", "7#9", "7#5", "7#5b9", "7#11", "min9b5", "maj7b5", "minmaj7", "minmaj9", "maj9#5", "min11", "maj7#11",
];

export function noteNames({ tonic, mode }: Key): string[] {
  const major = mode === "major" ? tonic : (tonic + 3) % 12;
  if ([5, 10, 3, 8, 1, 6].includes(major)) return FLATS;
  return [2, 9, 4, 11].includes(major) ? SHARPS : MIXED;
}

export function keyAt(keys: KeyChange[], beat: number): KeyChange {
  return keys[lastAtOrBefore(keys, beat, (k) => k.beat)];
}

/** Start a key on a beat, or with null let the previous key carry on through it. */
export function putKey(keys: KeyChange[], beat: number, key: Key | null): KeyChange[] {
  const others = keys.filter((k) => k.beat !== beat);
  return key ? [...others, { ...key, beat }].sort((a, b) => a.beat - b.beat) : others;
}

/** Chords from outside the key are named as in sheet music: Bbmaj7 in D major, but C#dim in D minor. */
function rootName(root: number, quality: string, key: Key): string {
  const degree = (root - key.tonic - (key.mode === "major" ? 0 : 3) + 24) % 12;
  if (![1, 3, 6, 8, 10].includes(degree)) return noteNames(key)[root];
  const leadsUp = degree === 6 || ([1, 8].includes(degree) && ["dim", "dim7", "hdim7", "min9b5"].includes(quality));
  return (leadsUp ? SHARPS : FLATS)[root];
}

/** Letters from the root to the note this many semitones above. */
const LETTERS_ABOVE = [0, 1, 1, 2, 2, 3, 4, 4, 4, 5, 6, 6];
/** Where that letter would be wrong: C7#11 has an F#, not a Gb. Charts also write Cmaj7b5/F#. */
const OTHER_LETTERS: Record<string, Record<number, number>> = { dim7: { 9: 6 }, "7#9": { 3: 1 }, "7#11": { 6: 3 }, maj7b5: { 6: 3 }, "maj7#11": { 6: 3 } };

/** Spell a note by its place in the chord, so the third of D is F# in every key. */
function chordNote(rootLetter: string, root: number, note: number, quality: string): string | undefined {
  const step = (note - root + 12) % 12;
  if (!QUALITIES[quality][1].includes(step)) return undefined;
  const place = OTHER_LETTERS[quality]?.[step] ?? LETTERS_ABOVE[step];
  const letter = "CDEFGAB"[("CDEFGAB".indexOf(rootLetter) + place) % 7];
  return [letter, `${letter}#`, `${letter}b`].find((name) => name === SHARPS[note] || name === FLATS[note]);
}

/** chordmaker/harmony.py names chords the same way for the PDF and the text. */
export function chordName({ root, quality, bass }: Pick<Chord, "root" | "quality" | "bass">, key: Key): string {
  if (root === null) return "N.C.";
  const name = rootName(root, quality, key);
  const text = name + QUALITIES[quality][0];
  if (bass === null || bass === root) return text;
  return `${text}/${chordNote(name[0], root, bass, quality) ?? noteNames(key)[bass]}`;
}

/** A note, spelled as in the chord it sounds with: C# over A7 in D minor. */
export function noteName(note: number, chord: Named | undefined, key: Key): string {
  const spelled = chord && chord.root !== null ? chordNote(rootName(chord.root, chord.quality, key)[0], chord.root, note % 12, chord.quality) : undefined;
  return spelled ?? noteNames(key)[note % 12];
}

/** The same with its octave: C#5. chordmaker/harmony.py does the same for the text. */
export function sungName(note: number, chord: Named | undefined, key: Key): string {
  return `${noteName(note, chord, key)}${Math.floor(note / 12) - 1}`;
}

export const keyName = (key: Key) => tr(key.mode === "major" ? "{note} mayor" : "{note} menor", { note: noteNames(key)[key.tonic] });

/** A beat by its place in the bar that starts at `first`. */
export const pulseName = (beat: number, first: number) => tr(beat % 1 ? "pulso {n} y medio" : "pulso {n}", { n: Math.floor(beat) - first + 1 });

const moveNote = (note: number | null, by: number) => (note === null ? null : (note + by + 12) % 12);

/** The same chords this many semitones up, or down below zero. chordmaker/transpose.py does the same for the PDF, the text and the MIDI. */
export function moveChords<T extends Named>(chords: T[], by: number): T[] {
  return by ? chords.map((c) => ({ ...c, root: moveNote(c.root, by), bass: moveNote(c.bass, by) })) : chords;
}

export function moveKeys(keys: KeyChange[], by: number): KeyChange[] {
  return by ? keys.map((k) => ({ ...k, tonic: (k.tonic + by + 12) % 12 })) : keys;
}

export function moveEdits(edits: JazzEdit[], by: number): JazzEdit[] {
  return by ? edits.map((e) => ({ ...e, chord: e.chord && moveChords([e.chord], by)[0] })) : edits;
}

/** The chords of the jazz version in another key. Its explanations name the ones it was written with, until a new one comes. */
export function movePlan(plan: Plan, by: number): Plan {
  if (!by) return plan;
  const changes = plan.changes.map((c) => ({ ...c, options: c.options.map((o) => ({ ...o, chords: moveChords(o.chords, by) })) }));
  return { ...plan, transpose: plan.transpose + by, base: moveChords(plan.base, by), changes };
}

function pitch(note: string): number | null {
  const natural = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }[note[0].toUpperCase()];
  if (natural === undefined) return null;
  return (natural + (note[1] === "#" ? 1 : note[1] === "b" ? 11 : 0)) % 12;
}

/** Read a typed chord such as "Bbm7/Ab". Returns null when it is not a chord we know. */
export function parseChord(text: string): Pick<Chord, "root" | "quality" | "bass"> | null {
  const clean = text.trim().replace(/♭/g, "b").replace(/♯/g, "#").replace(/\s+/g, "");
  if (/^n\.?c?\.?$/i.test(clean)) return { root: null, quality: "N", bass: null };
  const parts = /^([A-Ga-g][#b]?)(.*?)(?:\/([A-Ga-g][#b]?))?$/.exec(clean);
  if (!parts) return null;
  const quality = Object.keys(QUALITIES).find((q) => QUALITIES[q][0] === parts[2] || QUALITIES[q][2].includes(parts[2]));
  const root = pitch(parts[1]);
  if (quality === undefined || root === null) return null;
  const bass = parts[3] ? pitch(parts[3]) : null;
  return { root, quality, bass: bass === root ? null : bass };
}

/** Read what someone types for a beat: one chord, or two that share it, such as "Bb/D Eb". */
export function parseBeat(text: string): Named[] | null {
  const one = parseChord(text);
  if (one) return [one];
  const parts = text.replace(/[[\]]/g, " ").trim().split(/\s+/);
  const both = parts.map(parseChord);
  return both.length === 2 && both.every((c) => c !== null) ? both : null;
}

export function barsOf(song: Pick<Song, "bars" | "beats" | "beatsPerBar">): Bar[] {
  const starts = [...new Set([0, ...song.bars])].sort((a, b) => a - b);
  const pickup = starts.length > 1 && starts[1] < song.beatsPerBar;
  return starts.map((first, i) => ({ first, last: starts[i + 1] ?? song.beats.length, number: pickup ? i : i + 1 }));
}

/** The second a beat starts, or the middle of one. */
export function secondsAt(beats: number[], beat: number, duration: number): number {
  const whole = Math.floor(beat);
  const start = beats[whole] ?? duration;
  return beat === whole ? start : (start + (beats[whole + 1] ?? duration)) / 2;
}

/** The beats of a range, with the middle of those that hold a second chord. */
export function placesIn(first: number, last: number, halves: (beat: number) => boolean): number[] {
  const places = [];
  for (let beat = first; beat < last; beat++) places.push(beat, ...(halves(beat + 0.5) ? [beat + 0.5] : []));
  return places;
}

/** Index of the last item that starts at or before `value`, or 0. */
export function lastAtOrBefore<T>(items: T[], value: number, start: (item: T) => number): number {
  let low = 0;
  let high = items.length - 1;
  while (low < high) {
    const middle = Math.ceil((low + high) / 2);
    if (start(items[middle]) <= value) low = middle;
    else high = middle - 1;
  }
  return low;
}

export const same = (a: Named, b: Named) => a.root === b.root && a.quality === b.quality && a.bass === b.bass;

export function putChord(chords: Chord[], chord: Chord): Chord[] {
  return [...chords.filter((c) => c.beat !== chord.beat), chord].sort((a, b) => a.beat - b.beat);
}

export type Named = Pick<Chord, "root" | "quality" | "bass">;

/** A dominant without its third goes by three names: Absus4, Gb/Ab and Ebm7/Ab. */
function suspendedNames(low: number): Named[] {
  return [
    { root: low, quality: "sus4", bass: null },
    { root: (low + 10) % 12, quality: "maj", bass: low },
    { root: (low + 7) % 12, quality: "min7", bass: low },
  ];
}

/** Other names for what sounds, over the same bass note: Am7/C for C6, or Gb/Ab for Absus4. */
export function otherNames({ root, quality, bass }: Named): Named[] {
  if (root === null) return [];
  const low = bass ?? root;
  const notesOf = (r: number, q: string) => QUALITIES[q][1].map((step) => (r + step) % 12);
  const sameNotes = (notes: number[]) => [...new Set(notes)].sort().join() === [...new Set([low, ...notesOf(root, quality)])].sort().join();
  const isShown = (c: Named) => c.root === root && c.quality === quality;
  const suspended = suspendedNames(low);
  const names = suspended.some(isShown) ? suspended : [];
  for (let r = 0; r < 12; r++) {
    for (const q of QUALITY_ORDER) {
      // Em/C is a poor name for Cmaj7, so only the root shown may leave the bass out of the chord, as in Ab/Gb.
      if (sameNotes(r === root ? [low, ...notesOf(r, q)] : notesOf(r, q)) && !names.some((c) => c.root === r && c.quality === q)) {
        names.push({ root: r, quality: q, bass: r === low ? null : low });
      }
    }
  }
  return names.filter((c) => !isShown(c));
}

/** The chord written first and then the likeliest others, without those that `otherNames` already offers. */
export function shortlist(written: Named, likeliest: Named[]): Named[] {
  const offered = [written, ...otherNames(written)];
  return [written, ...likeliest.filter((c) => !offered.some((o) => same(o, c))).slice(0, 6)];
}

/** The option a person picked in this place, or the recommended one. */
export function chosen(change: Change, picks: Choice[]): Option | null {
  const picked = picks.find((p) => p.beat === change.beat)?.option;
  return change.options.find((o) => o.id === picked) ?? (change.optional ? null : change.options[0]);
}

const PHRASE = 4; // bars
/**
 * The ideas that carry a star on the sheet. Most bars have some, and a star in each would say nothing, so it is one in each four bars at most:
 * the one with more to choose from among those that move the harmony, in a bar the jazz version leaves as it was. One that is used, or where the person wrote, loses its star and no other takes it.
 */
export function starred(plan: Plan, bars: Bar[], picks: Choice[], edits: JazzEdit[]): number[] {
  const barOf = (beat: number) => lastAtOrBefore(bars, beat, (b) => b.first);
  const taken = new Set(plan.changes.filter((c) => !c.optional).map((c) => barOf(c.beat)));
  const best = new Map<number, Change>();
  for (const change of plan.changes) {
    const bar = barOf(change.beat);
    if (!change.optional || change.kind === "seventh" || taken.has(bar) || change.options.every((o) => o.clash)) continue;
    const phrase = Math.floor(bar / PHRASE);
    if (change.options.length > (best.get(phrase)?.options.length ?? 0)) best.set(phrase, change);
  }
  return [...best.values()].filter((c) => !chosen(c, picks) && !edits.some((e) => e.beat >= c.beat && e.beat < c.end)).map((c) => c.beat);
}

/** The jazz version with what the person picked, the original where they kept it, and over all that what they wrote. chordmaker/reharmony.py repeats this for the PDF and the text. */
export function jazzChords(plan: Plan, kept: number[], picks: Choice[], edits: JazzEdit[] = []): Chord[] {
  const at = new Map(plan.base.map((c) => [c.beat, c]));
  for (const change of plan.changes) {
    if (kept.includes(change.beat)) continue;
    for (const c of chosen(change, picks)?.chords ?? []) at.set(c.beat, { ...c, doubtful: at.get(c.beat)?.doubtful ?? false });
  }
  const sorted = [...at.values()].sort((a, b) => a.beat - b.beat);
  const proposed = sorted.filter((c, i) => i === 0 || !same(c, sorted[i - 1]));
  return edits.reduce((all, { beat, chord }) => (chord ? putChord(all, { ...chord, beat, doubtful: false }) : all.filter((c) => c.beat !== beat)), proposed);
}

/** What has to be written over the `proposed` jazz version so that it goes from `now` to `next`. A beat that ends up as proposed needs nothing. */
export function editsFor(edits: JazzEdit[], proposed: Chord[], now: Chord[], next: Chord[]): JazzEdit[] {
  const at = (chords: Chord[], beat: number) => chords.find((c) => c.beat === beat);
  const equal = (a: Chord | undefined, b: Chord | undefined) => (a && b ? same(a, b) : a === b);
  const touched = [...new Set([...now, ...next].map((c) => c.beat))].filter((beat) => !equal(at(now, beat), at(next, beat)));
  const written = touched.filter((beat) => !equal(at(proposed, beat), at(next, beat))).map((beat) => {
    const chord = at(next, beat);
    return { beat, chord: chord ? { root: chord.root, quality: chord.quality, bass: chord.bass } : null };
  });
  return [...edits.filter((e) => !touched.includes(e.beat)), ...written].sort((a, b) => a.beat - b.beat);
}

/** Give every chord equal to `old` the new value. */
export function replaceAll(chords: Chord[], old: Named, { root, quality, bass }: Named): Chord[] {
  return chords.map((c) => (same(c, old) ? { ...c, root, quality, bass, doubtful: false } : c)); // each one stays on its beat, also if the new one comes from another
}

export function countEqual(chords: Chord[], chord: Chord): number {
  return chords.filter((c) => same(c, chord)).length;
}

/** Rebuild the bars from one beat to the end, leaving the earlier ones alone. */
export function barsFrom(bars: number[], start: number, beatsPerBar: number, beats: number): number[] {
  const rest = [];
  for (let beat = start; beat < beats; beat += beatsPerBar) rest.push(beat);
  return [...bars.filter((b) => b < start), ...rest];
}
