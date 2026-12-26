import { expect, test } from "vitest";
import css from "./style.css?raw";

const [light, dark] = [":root {", ':root[data-theme="dark"] {'].map((start) => {
  const block = css.slice(css.indexOf(start), css.indexOf("}", css.indexOf(start)));
  return Object.fromEntries([...block.matchAll(/--([\w-]+): (#\w+)/g)].map(([, name, value]) => [name, value]));
});
const night = { ...light, ...dark };

function luminance(color: string) {
  const digits = color.length === 4 ? [...color.slice(1)].map((d) => d + d) : color.slice(1).match(/../g)!;
  const [r, g, b] = digits.map((d) => parseInt(d, 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(one: string, other: string) {
  const [low, high] = [luminance(one), luminance(other)].sort((a, b) => a - b);
  return (high + 0.05) / (low + 0.05);
}

test("every color has a name, so none stays light in the dark", () => {
  const rules = css.slice(css.lastIndexOf("}", css.indexOf("* { box-sizing")));
  expect(rules.match(/#[0-9a-f]{3,8}\b|\b(rgb|hsl)a?\(|\bwhite\b(?!-)/gi)).toBeNull();
});

test.each([["light", light], ["dark", night]])("texts can be read in %s", (_, colors) => {
  const pairs = [
    ...["ink", "soft", "accent", "berry"].flatMap((text) => ["mist", "paper", "raised"].map((ground) => [text, ground])),
    ...["ink", "accent", "berry"].flatMap((text) => ["sounding", "hover"].map((ground) => [text, ground])),
    ["ink", "playing"], ["accent", "playing"],
    ["on-accent", "accent"], ["on-clash", "clash"], ["paper", "soft"], ["on-amber", "amber"], ["on-amber", "petrol-light"],
    ["on-petrol", "petrol"], ["petrol-light", "petrol"], ["amber", "petrol"], ["petrol", "on-petrol"],
  ];
  const faint = pairs.map(([text, ground]) => ({ text, ground, ratio: contrast(colors[text], colors[ground]) })).filter((p) => p.ratio < 4.5);
  expect(faint).toEqual([]);
});
