import { expect, test } from "vitest";
import { composed, issue, keepFailure, mayReport, pageFailures } from "./reporting";

test("the report opens in GitHub with what the person wrote and what the app adds", () => {
  const url = new URL(issue("No suena\nnada más", composed(" No suena\nnada más ", "Harmoscope 1\n```")));
  expect(url.origin + url.pathname).toBe("https://github.com/EdgarConD/harmoscope/issues/new");
  expect(url.searchParams.get("title")).toBe("No suena");
  expect(url.searchParams.get("body")).toBe("No suena\nnada más\n\n```\nHarmoscope 1\n'''\n```");
});

test("a long one is cut where GitHub still opens it, without breaking a letter", () => {
  const url = issue("😀".repeat(200), composed("歌".repeat(100), "😀".repeat(5000)));
  expect(url.length).toBeLessThanOrEqual(7000);
  const { searchParams } = new URL(url);
  expect(searchParams.get("body")).toMatch(/^歌{100}\n\n```\n(😀)+\n…\n```$/u);
  expect(searchParams.get("title")).toBe(`${"😀".repeat(80)}…`);
});

test("only what the person cannot mend asks for a report", () => {
  expect(mayReport("Algo falló al procesar la petición. Vuelve a intentarlo.")).toBe(true);
  expect(mayReport("Ahí no hay ningún audio ni video.")).toBe(false);
});

test("the last failures of the page are kept, each one once and without the address of the computer", () => {
  const error = new TypeError("x is null");
  error.stack = "TypeError: x is null\n    at f (http://192.168.1.5:8765/assets/index.js:1:20)";
  for (const one of ["a", "b", error, error, "c"]) keepFailure(one);
  expect(pageFailures()).toEqual(["b", "TypeError: x is null\n  at f (/assets/index.js:1:20)", "c"]);
});
