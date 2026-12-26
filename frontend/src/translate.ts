import { useSyncExternalStore } from "react";
import en from "./translations/en.json";
import zh from "./translations/zh.json";

/** The languages of the app, each by its own name. chordmaker/translate.py has the same ones. */
export const TONGUES = { es: "Español", en: "English", zh: "中文" };
export type Tongue = keyof typeof TONGUES;
/** By this the browser draws Chinese characters as they are written in Chinese and not in Japanese. */
export const tagOf = (one: Tongue) => (one === "zh" ? "zh-Hans" : one);
/** What can be translated. The code has it in Spanish, and translations/*.json give it in the other languages. */
export type Text = keyof typeof en;
const BOOKS: Record<Exclude<Tongue, "es">, Record<Text, string>> = { en, zh };

const known = (code: string | null): code is Tongue => code !== null && Object.hasOwn(TONGUES, code);

/** The one that was chosen on this device or, until then, the first one of the browser that the app speaks. */
function first(): Tongue {
  try {
    const chosen = localStorage.getItem("language");
    if (known(chosen)) return chosen;
  } catch { /* private browsing: not remembered */ }
  return navigator.languages.map((tag) => tag.split("-")[0].toLowerCase()).find(known) ?? "en";
}

let current = first();
const listeners = new Set<() => void>();

export const tongue = () => current;

export function chooseTongue(next: Tongue) {
  try { localStorage.setItem("language", next); } catch { /* private browsing: not remembered */ }
  current = next;
  listeners.forEach((listener) => listener());
}

/** Draws the component again when the language changes. The whole page hangs from one that uses it, so only what is inside a `memo` needs its own. */
export const useTongue = () => useSyncExternalStore((listener) => {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}, tongue);

type Values = Record<string, string | number>;

/** This text in the language of the page. `values` fill the gaps, written as {name}. */
export function tr(text: Text, values: Values = {}): string {
  const said = current === "es" ? text : BOOKS[current][text];
  return said.replace(/\{(\w+)\}/g, (gap, name) => String(values[name] ?? gap));
}

/** `one` or `many`, with the number as {n}. */
export const plural = (n: number, one: Text, many: Text, values: Values = {}) => tr(n === 1 ? one : many, { n, ...values });

/** Sentences one after another, without the ones that are missing. Chinese puts no space between them. */
export const joined = (...sentences: (string | false | null | undefined)[]) => sentences.filter(Boolean).join(tr(" "));
