import type { Lyrics, Step } from "./lyrics";
import type { Chart, Key, Named, Plan, Song, SungNote } from "./music";
import { tongue, tr } from "./translate";
import { forgetUnsaved, forgetWords } from "./unsaved";

export interface SongSummary {
  id: string; title: string; artist: string; duration: number; key: Key; tempo: number;
  /** Changes with every new cover. 0 means there is none, and null that nobody looked yet. */
  cover: number | null;
  /** The name of the file it came from, without its ending, and its size in bytes if it is known. */
  file: string; size: number | null;
  /** The harmony at a glance: semitones from the key to the root of the chord, at regular steps. */
  shape: (number | null)[];
  /** Chords a person corrected, or null if it is not known. */
  corrected: number | null;
  /** How many earlier versions can be brought back. */
  earlier: number;
  /** How many of them keep only the lyrics. */
  reworded: number;
  /** How many of them were corrected on another computer at the same time as the current one, and nobody has looked at them yet. */
  crossed: number;
  /** The recording is in the cloud, and comes to the computer when someone opens the song. */
  away: boolean;
  /** The seconds missing at the end of its file, which came cut short or damaged. */
  lacks: number;
  /** Its chords are being detected again, or wait for it. */
  listening: boolean;
  /** Why they could not be, the last time. */
  problem: string | null;
  /** The notes of the voice. `silent` is when nobody sings. */
  voice: "ready" | "silent" | "none";
  /** Why the voice could not be listened to again, the last time. */
  voiceProblem: string | null;
  /** Nobody asked for them when the song was added, so they are not looked for on opening it. */
  voiceLater: boolean;
  /** Who wrote the lyrics, or why there are none. */
  lyrics: "heard" | "written" | "silent" | "failed" | "none";
}
/** Something the program is doing or has in line. Without a song, it is adding one: `asked` is the file or the link it comes from. */
export interface Task {
  id: string; kind: "chords" | "voice" | "lyrics"; status: "bringing" | "waiting" | "working"; song: string | null;
  name?: string; asked?: string; step?: Step; part?: number; size?: number;
}
/** A version from before the chords were detected again. `moment` is when it was set aside, in milliseconds, and names it. */
export interface Earlier { moment: number; corrected: number | null; /** Two computers corrected the song at once, and the other version stayed. */ crossed: boolean; /** Only the lyrics were replaced. */ words: boolean }

export class Conflict extends Error {}
/** The program writes its answers in the language of the page, which can be another than the one of the browser. */
const inTongue = (options?: RequestInit): RequestInit => ({ ...options, headers: { ...options?.headers, "Accept-Language": tongue() } });

/** The program does not answer: it is closed, or the network failed. */
export class Unreachable extends Error {}

/** The disk of the computer is full, so whatever comes after would fail too. */
export class Full extends Error {}

async function call(path: string, options?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api/songs${path}`, inTongue(options));
  } catch {
    throw new Unreachable(tr("Lunody no responde. Comprueba que su ventana siga abierta y vuelve a intentarlo."));
  }
  if (!response.ok) throw await refusal(response);
  return response;
}

/** What the program answered instead of what it was asked for. */
export async function refusal(response: Response): Promise<Error> {
  const detail = await response.json().then((body) => body.detail, () => null);
  if (response.status === 409) return new Conflict(detail);
  if (response.status === 507) return new Full(detail);
  return new Error(typeof detail === "string" ? detail : tr("Algo falló al procesar la petición. Vuelve a intentarlo."));
}

export const listSongs = (): Promise<SongSummary[]> => call("").then((r) => r.json());
export const getSong = (id: string): Promise<Song> => call(`/${id}`).then((r) => r.json());
export const getPlan = (id: string, signal?: AbortSignal): Promise<Plan> => call(`/${id}/reharmony`, { signal }).then((r) => r.json());
/**
 * What the voice sings, in the key of the recording. The first time, the song is listened to, which takes a while. Whoever stops waiting has to say so with
 * `signal`: a browser has only six requests going at once, and if all of them wait for voices nothing else arrives, not even the sound.
 */
export const getMelody = (id: string, signal?: AbortSignal): Promise<SungNote[]> => call(`/${id}/melody`, { signal }).then((r) => r.json());
/** Has the program listen to the voice when it can. It answers at once. If it already did, that is enough, unless it has to be done `again`. */
export const askForMelody = (id: string, again = false) => call(`/${id}/melody${again ? "?again=true" : ""}`, { method: "POST" });
/** The melody of the voice as a MIDI file. */
export const getMidi = (id: string): Promise<Blob> => call(`/${id}/midi`).then((r) => r.blob());
/** The likeliest chords between two beats, in the key of the recording. A song that kept only its chart is heard again the first time, which takes a while. */
export const getOptions = (id: string, start: number, end: number): Promise<Named[]> => call(`/${id}/options?start=${start}&end=${end}`).then((r) => r.json());
export const deleteSong = (id: string) => call(`/${id}`, { method: "DELETE" }).then(() => { forgetUnsaved(id); forgetWords(id); });
export const getAddresses = (): Promise<string[]> => fetch("/api/network").then((r) => r.json()).then((body) => body.addresses);
/** Where this same page is with https, if there is such an address. */
export const getSecurePage = async (): Promise<string | null> => {
  const { secure } = await (await fetch("/api/network")).json();
  return secure ? `https://${location.hostname}:${secure}/${location.hash}` : null;
};
/** The version of the program that answers, or null if it is too old to say. Fails if nothing answers. */
export const getVersion = (): Promise<string | null> => fetch("/api/version", { cache: "no-store" }).then((r) => (r.ok ? r.json().then((body) => body.version) : null));
/** A version newer than this one that was published, or null, and the page to download it from. */
export interface Update { version: string | null; page: string }
export const getUpdate = (): Promise<Update> => fetch("/api/update").then((r) => { if (!r.ok) throw new Error(); return r.json(); });
/** What the program knows of itself and of its last failures. */
export const getReport = (): Promise<string> => fetch("/api/report").then((r) => { if (!r.ok) throw new Error(); return r.json(); }).then((body) => body.text);
export const mediaUrl = (id: string) => `/api/songs/${id}/media`;
/** Samples of the recording: stereo, 16 bits, from one frame on, moved some semitones, with the voice or without it. */
export const soundUrl = (id: string, rate: number, start: number, frames: number, semitones: number, voice: boolean) =>
  `/api/songs/${id}/sound?rate=${rate}&start=${start}&frames=${frames}&semitones=${semitones}${voice ? "" : "&voice=false"}`;
export const getExport = (id: string, format: "pdf" | "text", version: "original" | "jazz", lyrics = false): Promise<Blob> =>
  call(`/${id}/${format}?version=${version}${lyrics ? "&lyrics=true" : ""}`).then((r) => r.blob());

/** Without `voice`, the notes of the voice are not looked for until someone asks. */
export function addSong(file: File, voice: boolean, signal: AbortSignal): Promise<Song> {
  const body = new FormData();
  body.append("file", file);
  body.append("voice", String(voice));
  return call("", { method: "POST", body, signal }).then((r) => r.json());
}

/** Adds the song that is in a file on the internet. */
export const addLink = (url: string, voice: boolean, signal: AbortSignal): Promise<Song> =>
  call("/link", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url, voice }), signal }).then((r) => r.json());

/** Returns the new revision. Fails when another device saved first, so nobody's corrections are lost. */
export function saveSong(id: string, { title, keys, beatsPerBar, bars, chords, jazzKept, jazzPicks, jazzEdits, jazzLevel, transpose }: Chart, revision: number): Promise<number> {
  return call(`/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, keys, beatsPerBar, bars, chords, jazzKept, jazzPicks, jazzEdits, jazzLevel, transpose, revision }),
  }).then((r) => r.json()).then((body) => body.revision);
}

/** Looks for the cover of the songs where nobody did, and lists all of them again. */
export const lookForCovers = (): Promise<SongSummary[]> => call("/covers", { method: "POST" }).then((r) => r.json());
export const coverUrl = (id: string, version: number) => `/api/songs/${id}/cover?v=${version}`;
export const removeCover = (id: string) => call(`/${id}/cover`, { method: "DELETE" });
export function changeCover(id: string, picture: File) {
  const body = new FormData();
  body.append("file", picture);
  return call(`/${id}/cover`, { method: "PUT", body });
}
export const describeSong = (id: string, title: string, artist: string) =>
  call(`/${id}/details`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title, artist }) });
/** Has the program hear the song again when it can. It answers at once. The version it replaces is kept. */
export const redetect = (id: string) => call(`/${id}/redetect`, { method: "POST" });
export const getEarlier = (id: string): Promise<Earlier[]> => call(`/${id}/earlier`).then((r) => r.json());
/** Whoever saw that there is another version does not have to be told again. */
export const lookedAt = (id: string) => call(`/${id}/crossed`, { method: "DELETE" });
/** Where the songs are, on the computer where the program runs. `shared` is when the person chose the folder, and other computers may use it too. */
export interface Place { folder: string; shared: boolean }
export const getPlace = (): Promise<Place> => fetch("/api/library").then((r) => { if (!r.ok) throw new Error(); return r.json(); });
export const bringBack = (id: string, moment: number) => call(`/${id}/earlier/${moment}`, { method: "POST" });

export const getWork = (): Promise<Task[]> => fetch("/api/work").then((r) => { if (!r.ok) throw new Error(); return r.json(); });
/** Cancels something that waits or is going on. */
export const dropTask = (id: string) => fetch(`/api/work/${id}`, { method: "DELETE" });

const json = (method: string, body: object): RequestInit => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
export const getLyrics = (id: string): Promise<Lyrics> => call(`/${id}/lyrics`).then((r) => r.json());
/** Has the app write the lyrics from the voice. It answers at once and works on; without a language it finds out by itself. `afresh` is without what it heard another time. */
export const hearLyrics = (id: string, language: string | null, afresh = false): Promise<Lyrics> => call(`/${id}/lyrics`, json("POST", { language, afresh })).then((r) => r.json());
/** Leaves the work half done, or forgets why it failed. The lyrics there were stay. */
export const stopLyrics = (id: string): Promise<Lyrics> => call(`/${id}/lyrics/work`, { method: "DELETE" }).then((r) => r.json());
/** Gives the lyrics written by a person, to find when each word is sung. */
export const giveLyrics = (id: string, text: string): Promise<Lyrics> => call(`/${id}/lyrics`, json("PUT", { text })).then((r) => r.json());

/** Something trained that the app uses to listen. `here` is how many of its bytes are on the computer now, and `note` what its licence leaves unclear or what else there is to know. */
export interface Model { use: string; name: string; what: string; by: string; licence: string; link?: string; note?: string; size: number; here: number; optional: boolean }
export interface Installed { models: Model[]; folders: { app: string; fetched: string } }
export const getModels = (): Promise<Installed> => fetch("/api/models", inTongue()).then((r) => {
  if (!r.ok) throw new Error();
  return r.json();
}).catch(() => { throw new Error(tr("No se pudo leer la lista. Comprueba que la ventana de Lunody siga abierta y vuelve a intentarlo.")); });
