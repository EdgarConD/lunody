import { afterEach, describe, expect, it } from "vitest";
import { keyName, pulseName } from "./music";
import { chooseTongue, joined, plural, tr } from "./translate";
import en from "./translations/en.json";
import zh from "./translations/zh.json";

const BOOKS: [string, Record<string, string>][] = [["en", en], ["zh", zh]];
const gaps = (text: string) => (text.match(/\{\w+\}/g) ?? []).sort();

afterEach(() => chooseTongue("es"));

describe("translations", () => {
  // A text of the code that has no translation does not compile.
  it.each(BOOKS)("have the same texts in %s, with the same gaps", (_, book) => {
    expect(Object.keys(book).sort()).toEqual(Object.keys(en).sort());
    for (const [text, said] of Object.entries(book)) {
      expect(gaps(said), text).toEqual(gaps(text));
      if (text !== " ") expect(said.trim(), text).not.toBe("");
    }
  });

  it("leave no text that the code no longer has", () => {
    const code = Object.entries(import.meta.glob<string>("./*.{ts,tsx}", { eager: true, query: "?raw", import: "default" }))
      .filter(([name]) => !name.includes(".test.")).map(([, text]) => text).join("\n");
    expect(Object.keys(en).filter((text) => !code.includes(JSON.stringify(text)))).toEqual([]);
  });
});

it("writes each language in its own way", () => {
  const say = () => [plural(1, "{n} canción añadida.", "{n} canciones añadidas."), plural(2, "{n} canción añadida.", "{n} canciones añadidas."), keyName({ tonic: 1, mode: "major" }), pulseName(6.5, 4),
    joined(tr("Los tiempos son por canción."), false, tr("No se puede deshacer."))];
  expect(say()).toEqual(["1 canción añadida.", "2 canciones añadidas.", "Db mayor", "pulso 3 y medio", "Los tiempos son por canción. No se puede deshacer."]);
  chooseTongue("en");
  expect(say()).toEqual(["1 song added.", "2 songs added.", "Db major", "beat 3 and a half", "The times are per song. This cannot be undone."]);
  chooseTongue("zh");
  expect(say()).toEqual(["已添加 1 首歌。", "已添加 2 首歌。", "Db 大调", "第 3 拍半", "时间按每首歌计算。此操作无法撤销。"]);
});

it("does not take the text of a song for a gap", () => {
  expect(tr("Cancelar {song}", { song: "{n} $& veces" })).toBe("Cancelar {n} $& veces");
});
