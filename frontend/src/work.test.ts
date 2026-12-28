import { expect, test } from "vitest";
import type { Adding } from "./adding";
import type { SongSummary, Task } from "./api";
import { partsOf, queued } from "./work";

const song = (id: string, more: Partial<SongSummary> = {}): SongSummary => ({ id, title: id, artist: "", duration: 200, key: { tonic: 0, mode: "major" }, tempo: 90, cover: 0, file: id, size: null, shape: [],
  corrected: 0, earlier: 0, reworded: 0, crossed: 0, lacks: 0, away: false, listening: false, problem: null, voice: "none", voiceProblem: null, voiceLater: false, lyrics: "none", ...more });
const file = (name: string, link?: string) => ({ name, link, send: async () => { throw new Error(); } });
const adding = (now: string | null, ...waiting: string[]): Adding => ({ now: now === null ? null : file(now), waiting: waiting.map((name) => file(name)), done: 0, total: 0, added: [], refused: [], known: 0, halted: "" });
const task = (id: string, more: Partial<Task>): Task => ({ id, kind: "chords", status: "working", song: null, ...more });

test("the queue tells once each song that is added here, with the name the program found", () => {
  expect(queued(adding(null), [], [])).toEqual([]);
  expect(queued(adding("a.mp3", "b.mp3"), [], []).map((one) => [one.name, one.waits])).toEqual([["a", false], ["b", true]]);
  const tasks = [task("1", { name: "Suya", asked: "suya.mp3" }), task("2", { name: "A", asked: "a.mp3", status: "waiting" })];
  const items = queued(adding("a.mp3", "b.mp3"), tasks, []);
  expect(items.map((one) => [one.name, one.waits, Boolean(one.file)])).toEqual([["Suya", false, false], ["A", true, false], ["b", true, true]]);
  expect(items[1].id).toBe(queued(adding("a.mp3"), [], [])[0].id); // the same line before and after the program has it
  expect(queued(adding("a.mp3"), [], [])[0].sending).toBe("a.mp3");
});

test("what is going on comes first, and each kind says how to cancel it", () => {
  const songs = [song("x"), song("y"), song("z")];
  const items = queued(adding(null), [
    task("1", { song: "x", status: "waiting" }), task("2", { song: "y", kind: "lyrics", step: "words", part: 0.4 }), task("3", { song: "z", kind: "lyrics", status: "waiting", step: "queue" }),
    task("4", { song: "y", kind: "chords" }), task("5", { song: "gone" }), task("6", { song: "x", kind: "lyrics", step: "stopping" }),
  ], songs);
  expect(items.map(({ id, waits, task: drop, lyrics }) => [id, waits, drop ?? lyrics])).toEqual([["2", false, "y"], ["4", false, "4"], ["6", false, undefined], ["1", true, "1"], ["3", true, "z"]]);
  expect(items[0]).toMatchObject({ part: 0.4, says: "Escribiendo la letra: 40 %" });
});

test("a link downloads before its chords are found", () => {
  const link = "https://a/b.mp3";
  const at = (status: Task["status"]) => queued({ ...adding(null), now: file(link, link) }, [task("1", { name: link, asked: link, status })], [])[0].says;
  expect([at("bringing"), at("working")]).toEqual(["Descargando", "Buscando sus acordes"]);
});

test("each part of a song is there, missing, going on or failed", () => {
  const states = (...given: Parameters<typeof partsOf>) => partsOf(...given).map((one) => one.state);
  expect(states(song("a"), [])).toEqual(["ready", "none", "none"]);
  expect(states(song("a", { voice: "silent", lyrics: "failed" }), [])).toEqual(["ready", "ready", "failed"]);
  expect(states(song("a", { voice: "ready", lyrics: "written" }), [task("1", { song: "a", kind: "lyrics" }), task("2", { song: "b" })])).toEqual(["ready", "ready", "working"]);
  expect(partsOf(song("a", { voice: "ready", voiceProblem: "No se pudo." }), [])[1]).toMatchObject({ state: "failed", says: "No se pudo." });
  expect(partsOf(song("a", { corrected: 1 }), [])[0].says).toBe("Listos, con 1 corregido a mano");
});
