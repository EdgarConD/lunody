import loops from "./sounds/loops.json";

/** What can play the chords, in the order it is offered. */
export const SOUNDS = {
  piano: "Piano de cola",
  electric: "Piano eléctrico",
  organ: "Órgano",
  guitar: "Guitarra",
  strings: "Cuerdas",
  simple: "Sencillo",
} as const;
export type Sound = keyof typeof SOUNDS;
type Recorded = Exclude<Sound, "simple">;

/** How loud each note is, so that all the sounds are as loud as each other, and the seconds it takes to die once it is let go. */
const SETTINGS: Record<Recorded, { gain: number; release: number }> = {
  piano: { gain: 0.235, release: 0.09 },
  electric: { gain: 0.105, release: 0.07 },
  organ: { gain: 0.15, release: 0.04 },
  guitar: { gain: 0.13, release: 0.09 },
  strings: { gain: 0.19, release: 0.12 },
};

const LOWEST = 36; // the first note recorded; from there on, one every three semitones
const LOOP_FROM = 1.5; // seconds, as in tools/export_sounds.py

const files = import.meta.glob<string>("./sounds/*/*.mp3", { eager: true, query: "?url", import: "default" });

/** A recorded note. `begin` is where it is first heard, because each browser puts a different silence before an MP3. */
interface Sample { buffer: AudioBuffer; begin: number; loop: number | undefined }

export interface Sampled {
  gain: number;
  release: number;
  /** A note from 36 to 73, sounding from a second of the audio clock on. */
  voice(context: BaseAudioContext, note: number, at: number): AudioBufferSourceNode;
}

let last: { sound: Recorded; ready: Promise<Sampled> } | undefined;

/** Get a sound ready to play. Only the last one is kept, because once decoded they take some memory. */
export function load(context: BaseAudioContext, sound: Recorded): Promise<Sampled> {
  if (last?.sound !== sound) {
    const ready = fetchAll(context, sound);
    last = { sound, ready };
    ready.catch(() => { if (last?.ready === ready) last = undefined; }); // so it can be asked for again
  }
  return last!.ready;
}

async function fetchAll(context: BaseAudioContext, sound: Recorded): Promise<Sampled> {
  const lengths = (loops as Record<string, Record<string, number>>)[sound];
  const paths = Object.keys(files).filter((path) => path.startsWith(`./sounds/${sound}/`)).sort();
  const samples = await Promise.all(paths.map(async (path, i): Promise<Sample> => {
    const response = await fetch(files[path]);
    if (!response.ok) throw new Error(response.statusText);
    const buffer = await context.decodeAudioData(await response.arrayBuffer());
    return { buffer, begin: firstHeard(buffer), loop: lengths?.[LOWEST + i * 3] };
  }));
  return {
    ...SETTINGS[sound],
    voice(context, note, at) {
      const index = Math.min(samples.length - 1, Math.max(0, Math.round((note - LOWEST) / 3)));
      const { buffer, begin, loop } = samples[index];
      const source = context.createBufferSource();
      source.buffer = buffer;
      source.playbackRate.value = 2 ** ((note - LOWEST - index * 3) / 12);
      if (loop) {
        source.loop = true;
        source.loopStart = begin + LOOP_FROM;
        source.loopEnd = begin + LOOP_FROM + loop;
      }
      source.start(at, begin);
      return source;
    },
  };
}

function firstHeard(buffer: AudioBuffer): number {
  const samples = buffer.getChannelData(0);
  let loudest = 0;
  for (const x of samples) loudest = Math.max(loudest, Math.abs(x));
  const first = samples.findIndex((x) => Math.abs(x) > loudest * 0.01);
  return Math.max(0, first / buffer.sampleRate - 0.001);
}
