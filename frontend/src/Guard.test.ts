import { expect, test } from "vitest";
import { compare } from "./Guard";

test("the page notices a program of another version", () => {
  expect(compare("0.14.1", "0.14.1")).toBe("same");
  expect(compare(null, "0.14.1")).toBe("older");
  expect(compare("0.9.2", "0.14.1")).toBe("older");
  expect(compare("0.15.0", "0.14.1")).toBe("newer");
});
