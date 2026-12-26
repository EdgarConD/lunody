import type { Chart, Key, Named, Plan, Song, SungNote } from "./music";

export interface SongSummary { id: string; title: string; duration: number; key: Key; tempo: number }

export class Conflict extends Error {}

async function call(path: string, options?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api/songs${path}`, options);
  } catch {
    throw new Error("Chord Maker no responde. Comprueba que su ventana siga abierta y vuelve a intentarlo.");
  }
  if (!response.ok) {
    const detail = await response.json().then((body) => body.detail, () => null);
    if (response.status === 409) throw new Conflict(detail);
    throw new Error(typeof detail === "string" ? detail : "Algo falló al procesar la petición. Vuelve a intentarlo.");
  }
  return response;
}

export const listSongs = (): Promise<SongSummary[]> => call("").then((r) => r.json());
export const getSong = (id: string): Promise<Song> => call(`/${id}`).then((r) => r.json());
export const getPlan = (id: string): Promise<Plan> => call(`/${id}/reharmony`).then((r) => r.json());
/** What the voice sings. The first time, the song is listened to, which takes a while. */
export const getMelody = (id: string): Promise<SungNote[]> => call(`/${id}/melody`).then((r) => r.json());
/** The melody of the voice as a MIDI file. */
export const getMidi = (id: string): Promise<Blob> => call(`/${id}/midi`).then((r) => r.blob());
/** The likeliest chords between two beats. The first time, a song from before version 0.9 is heard again, which takes a while. */
export const getOptions = (id: string, start: number, end: number): Promise<Named[]> => call(`/${id}/options?start=${start}&end=${end}`).then((r) => r.json());
export const deleteSong = (id: string) => call(`/${id}`, { method: "DELETE" });
export const getAddresses = (): Promise<string[]> => fetch("/api/network").then((r) => r.json()).then((body) => body.addresses);
/** The version of the program that answers, or null if it is too old to say. Fails if nothing answers. */
export const getVersion = (): Promise<string | null> => fetch("/api/version", { cache: "no-store" }).then((r) => (r.ok ? r.json().then((body) => body.version) : null));
export const mediaUrl = (id: string) => `/api/songs/${id}/media`;
/** Samples of the recording: stereo, 16 bits, from one frame on. */
export const soundUrl = (id: string, rate: number, start: number, frames: number) => `/api/songs/${id}/sound?rate=${rate}&start=${start}&frames=${frames}`;
export const getExport = (id: string, format: "pdf" | "text", version: "original" | "jazz"): Promise<Blob> =>
  call(`/${id}/${format}?version=${version}`).then((r) => r.blob());

export function addSong(file: File): Promise<Song> {
  const body = new FormData();
  body.append("file", file);
  return call("", { method: "POST", body }).then((r) => r.json());
}

/** Returns the new revision. Fails when another device saved first, so nobody's corrections are lost. */
export function saveSong(id: string, { title, keys, beatsPerBar, bars, chords, jazzKept, jazzPicks, jazzLevel }: Chart, revision: number): Promise<number> {
  return call(`/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, keys, beatsPerBar, bars, chords, jazzKept, jazzPicks, jazzLevel, revision }),
  }).then((r) => r.json()).then((body) => body.revision);
}
