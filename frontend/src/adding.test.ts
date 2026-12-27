import { expect, test, vi } from "vitest";
import { choose, dropped, fromFile, linksIn, Queue, type Wanted } from "./adding";
import { Conflict, Full, Unreachable } from "./api";

const file = (path: string, size = 10, type = "") => ({ name: path.split("/").at(-1)!, webkitRelativePath: path.includes("/") ? path : "", size, type }) as File;
const wanted = (name: string, send: (stop: AbortSignal) => Promise<unknown> = async () => ({ id: name })): Wanted => ({ name, send: send as Wanted["send"] });
const idle = (queue: Queue) => vi.waitFor(() => expect(queue.state.now).toBeNull());

test("of a folder, only the songs that are not here yet, in the order of their names", () => {
  const files = [file("d/10 b.mp3"), file("d/2 a.MP3"), file("d/cover.jpg", 1, "image/jpeg"), file("d/._2 a.mp3"), file("d/notes.txt"), file("d/x", 5, "audio/mpeg"),
    file("d/Ópera.flac".normalize("NFD")), file("d/old.m4a"), file("e/Intro.mp3", 7)];
  const songs = [{ file: "Ópera", size: 10 }, { file: "old", size: null }, { file: "Intro", size: 8 }]; // the last one is of another record
  const { fresh, known } = choose(files, songs);
  expect(fresh.map((f) => f.name)).toEqual(["2 a.MP3", "10 b.mp3", "x", "Intro.mp3"]);
  expect(known).toBe(2);
});

test("a file chosen on its own always goes in", () => {
  expect(choose([file("a.xyz")], [{ file: "a", size: 10 }])).toEqual({ fresh: [file("a.xyz")], known: 0 });
});

test("links can come one per line, repeated or with spaces", () => {
  expect(linksIn(" https://a/1.mp3\n\nhttps://a/2.mp3  https://a/1.mp3\r\n")).toEqual(["https://a/1.mp3", "https://a/2.mp3"]);
  expect(linksIn("  \n")).toEqual([]);
});

test("songs go in one at a time, the ones that fail say why, and later ones join", async () => {
  const queue = new Queue();
  let together = 0, most = 0;
  const slow = async () => { most = Math.max(most, ++together); await new Promise((r) => setTimeout(r, 5)); together--; return { id: "x" }; };
  queue.add([wanted("a", slow), { ...wanted("b", async () => { throw new Error("no"); }), link: "b" }], 1);
  queue.add([wanted("c", slow)], 2);
  expect(queue.state).toMatchObject({ now: { name: "a" }, done: 0, total: 3, known: 3 });
  await idle(queue);
  expect(most).toBe(1);
  expect(queue.state).toMatchObject({ done: 3, total: 3, refused: [{ name: "b", link: "b", reason: "no" }], halted: "" });
  expect(queue.state.added).toHaveLength(2);
  queue.add([], 4); // everything was here already
  expect(queue.state).toMatchObject({ now: null, total: 0, known: 4, added: [], refused: [] });
});

test("it can end with the song it is on", async () => {
  const queue = new Queue();
  queue.add([wanted("a"), wanted("b"), wanted("c")]);
  queue.stop();
  expect(queue.state.total).toBe(1);
  await idle(queue);
  expect(queue.state.added).toHaveLength(1);
});

test("one that waits can be taken out without touching the rest", async () => {
  const queue = new Queue(), out = wanted("b");
  queue.add([wanted("a"), out, wanted("c")]);
  queue.remove(out);
  queue.remove(out);
  expect(queue.state).toMatchObject({ total: 2, waiting: [{ name: "c" }] });
  await idle(queue);
  expect(queue.state).toMatchObject({ done: 2, added: [{ id: "a" }, { id: "c" }] });
});

test("one cancelled in the program does not count as a failure", async () => {
  const queue = new Queue();
  queue.add([wanted("a", async () => { throw new Conflict("out"); }), wanted("b")]);
  await idle(queue);
  expect(queue.state).toMatchObject({ done: 1, total: 1, refused: [], added: [{ id: "b" }] });
});

test("the one that is being sent can be cancelled, and the next one goes on", async () => {
  const queue = new Queue();
  queue.add([wanted("a", (stop) => new Promise((_, fail) => { stop.addEventListener("abort", () => fail(new Unreachable("No responde."))); })), wanted("b")]);
  queue.cancel();
  await idle(queue);
  expect(queue.state).toMatchObject({ done: 1, total: 1, refused: [], halted: "", added: [{ id: "b" }] });
});

test("if the program stops answering, the rest are not tried one by one", async () => {
  const queue = new Queue(), last = vi.fn();
  queue.add([wanted("a"), wanted("b", async () => { throw new Unreachable("No responde."); }), wanted("c", last)]);
  await idle(queue);
  expect(last).not.toHaveBeenCalled();
  expect(queue.state).toMatchObject({ halted: "No responde. Quedaron 2 sin añadir.", refused: [] });
  expect(queue.state.added).toHaveLength(1);
});

test("with the disk full the rest are not tried either", async () => {
  const queue = new Queue(), last = vi.fn();
  queue.add([wanted("a", async () => { throw new Full("Está lleno."); }), wanted("b", last)]);
  await idle(queue);
  expect(last).not.toHaveBeenCalled();
  expect(queue.state).toMatchObject({ halted: "Está lleno. Quedaron 2 sin añadir.", refused: [] });
});

test("a folder dropped on the page gives what is inside, however deep and however many", async () => {
  const single = (name: string) => ({ isFile: true, file: (give: (f: File) => void) => give(file(name)) });
  const folder = (...inside: unknown[]) => ({ isFile: false, createReader: () => ({ readEntries: (give: (some: unknown[]) => void) => give(inside.splice(0, 2)) }) });
  const data = (entries: unknown[], files: File[]) => ({ items: entries.map((entry) => ({ webkitGetAsEntry: () => entry })), files }) as unknown as DataTransfer;
  const found = await dropped(data([folder(single("1"), single("2"), folder(single("3")), single("4"), single("5")), single("6")], []));
  expect(found.map((f) => f.name)).toEqual(["1", "2", "3", "4", "5", "6"]);
  expect(await dropped(data([null], [file("a")]))).toHaveLength(1);
});

test("what is wanted of a new song is asked for once its chords are there", async () => {
  const asked: string[] = [];
  vi.stubGlobal("fetch", async (path: string, options?: RequestInit) => {
    asked.push(`${options?.method ?? "GET"} ${path}${options?.body instanceof FormData ? ` voice=${options.body.get("voice")}` : ""}`);
    if (path.endsWith("/lyrics")) throw new Error("no"); // the song is there all the same
    return new Response(JSON.stringify({ id: "x" }));
  });
  const send = (wants: { voice: boolean; lyrics: boolean }) => fromFile(wants)(new File(["a"], "a.mp3")).send(new AbortController().signal);
  await expect(send({ voice: false, lyrics: false })).resolves.toEqual({ id: "x" });
  expect(asked.splice(0)).toEqual(["POST /api/songs voice=false"]);
  await expect(send({ voice: true, lyrics: true })).resolves.toEqual({ id: "x" });
  expect(asked).toEqual(["POST /api/songs voice=true", "POST /api/songs/x/melody", "POST /api/songs/x/lyrics"]);
  vi.unstubAllGlobals();
});
