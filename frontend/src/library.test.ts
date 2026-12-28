import { expect, test } from "vitest";
import type { SongSummary } from "./api";
import { matches, ordered, savedChoice, shortTitle, steps, VIEWS } from "./library";

const song = (title: string, artist = "", tonic = 0, tempo = 90, mode: "major" | "minor" = "major"): SongSummary =>
  ({ id: title, title, artist, duration: 200, key: { tonic, mode }, tempo, cover: 0, file: title, size: null, shape: [], corrected: 0, earlier: 0, reworded: 0, crossed: 0, lacks: 0, away: false, listening: false, problem: null, voice: "none", voiceProblem: null, voiceLater: false, lyrics: "none" });

test.each([
  ["Imagine (Remastered 2010) - John Lennon", "John Lennon", "Imagine (Remastered 2010)"],
  ["Luis Miguel - El Día Que Me Quieras (Video Oficial)", "luis miguel", "El Día Que Me Quieras (Video Oficial)"],
  ["Brian McKnight - One Last Cry", "BrianMcKnightVEVO", "Brian McKnight - One Last Cry"],
  ["Adele", "Adele", "Adele"],
  ["Adele - ", "Adele", "Adele - "],
  ["Non-Stop", "Stop", "Non-Stop"],
  ["一千年以後 - 林俊傑", "林俊傑", "一千年以後"],
  ["Sin artista - Nadie", "", "Sin artista - Nadie"],
])("the title %s by %s is shown as %s", (title, artist, shown) => expect(shortTitle({ title, artist })).toBe(shown));

test("the search ignores accents, capitals and the order of the words, in any alphabet", () => {
  const korean = song("[HIT] 불후의 명곡2-손승연 - 그 후로 오랫동안.20140906", "KBS Kpop", 10);
  expect(["오랫동안 손승연", "kbs", "bb MAYOR", "hit 2014", " "].every((search) => matches(korean, search))).toBe(true);
  expect(matches(song("El Día Que Me Quieras"), "dia quieras")).toBe(true);
  expect(matches(song("El Dia Que Me Quieras"), "día")).toBe(true);
  expect(matches(korean, "kbs imagine")).toBe(false);
});

test("songs are put in order, and the ones without an artist go last", () => {
  const songs = [song("Zamba", "", 0, 120), song("[HIT] Élan", "Beto", 7, 60), song("ana", "Zoé", 0, 90, "minor"), song("Imagine 10", "Beto", 2, 60), song("Imagine 9", "Beto", 2, 60)];
  const titles = (order: Parameters<typeof ordered>[1]) => ordered(songs, order).map((s) => s.title);
  expect(titles("recent")).toEqual(songs.map((s) => s.title));
  expect(titles("title")).toEqual(["ana", "[HIT] Élan", "Imagine 9", "Imagine 10", "Zamba"]);
  expect(titles("artist")).toEqual(["[HIT] Élan", "Imagine 9", "Imagine 10", "ana", "Zamba"]);
  expect(titles("key")).toEqual(["Zamba", "ana", "Imagine 9", "Imagine 10", "[HIT] Élan"]);
  expect(ordered([{ ...song("b"), duration: 90 }, { ...song("a"), duration: 300 }, { ...song("c"), duration: 60 }], "duration").map((s) => s.title)).toEqual(["c", "b", "a"]);
  expect(titles("tempo")).toEqual(["[HIT] Élan", "Imagine 9", "Imagine 10", "ana", "Zamba"]);
});

test("the drawn cover joins what stays on the same chord and leaves the silence empty", () => {
  expect(steps([0, 0, null, 0, 5, 5])).toEqual([{ at: 0, long: 2, root: 0 }, { at: 3, long: 1, root: 0 }, { at: 4, long: 2, root: 5 }]);
});

test("a choice that is missing, unknown or cannot be read gives the usual one", () => {
  const keep = (found: string | null) => { globalThis.localStorage = { getItem: () => found } as unknown as Storage; };
  const kept = [null, "rows", "toString"].map((found) => { keep(found); return savedChoice("view", VIEWS, "cards"); });
  expect(kept).toEqual(["cards", "rows", "cards"]);
  globalThis.localStorage = { getItem: () => { throw new Error("private"); } } as unknown as Storage;
  expect(savedChoice("view", VIEWS, "cards")).toBe("cards");
});
