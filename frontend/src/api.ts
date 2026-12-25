import type { Chart, Key, Song } from "./music";

export interface SongSummary { id: string; title: string; duration: number; key: Key; tempo: number }

async function call(path: string, options?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api/songs${path}`, options);
  } catch {
    throw new Error("Chord Maker no responde. Comprueba que su ventana siga abierta y vuelve a intentarlo.");
  }
  if (!response.ok) {
    const detail = await response.json().then((body) => body.detail, () => null);
    throw new Error(typeof detail === "string" ? detail : "Algo falló al procesar la petición. Vuelve a intentarlo.");
  }
  return response;
}

export const listSongs = (): Promise<SongSummary[]> => call("").then((r) => r.json());
export const getSong = (id: string): Promise<Song> => call(`/${id}`).then((r) => r.json());
export const deleteSong = (id: string) => call(`/${id}`, { method: "DELETE" });
export const mediaUrl = (id: string) => `/api/songs/${id}/media`;
export const getPdf = (id: string): Promise<Blob> => call(`/${id}/pdf`).then((r) => r.blob());

export function addSong(file: File): Promise<Song> {
  const body = new FormData();
  body.append("file", file);
  return call("", { method: "POST", body }).then((r) => r.json());
}

export function saveSong(id: string, { title, key, beatsPerBar, bars, chords }: Chart) {
  return call(`/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, key, beatsPerBar, bars, chords }),
  });
}
