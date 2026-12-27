import { tr, type Text } from "./translate";

const ISSUES = "https://github.com/EdgarConD/harmoscope/issues/new";
const LONGEST = 7000; // letters of an address that GitHub still opens
const KEPT = 3;

/** What the app says when it does not know the cause, so the person cannot mend it alone. */
const UNKNOWN: Text[] = ["Algo falló al procesar la petición. Vuelve a intentarlo.", "No se pudo volver a escuchar esta canción. Sus acordes siguen como estaban.", "No se pudo escribir la letra de esta canción. Vuelve a intentarlo."];
export const mayReport = (said: string) => UNKNOWN.some((one) => said === tr(one));

const failures: string[] = [];

/** Remembers a failure of the page, until it is loaded again. */
export function keepFailure(error: unknown) {
  const said = error instanceof Error ? `${error.name}: ${error.message}\n${(error.stack ?? "").split("\n").filter((line) => /:\d+:\d+/.test(line)).slice(0, 5).map((line) => `  ${line.trim().replace(/https?:\/\/[^/]+/g, "")}`).join("\n")}` : String(error);
  if (!failures.includes(said)) failures.push(said.trimEnd());
  if (failures.length > KEPT) failures.shift();
}
export const pageFailures = (): string[] => [...failures];

export function watchFailures() {
  window.addEventListener("error", (event) => { if (event.error) keepFailure(event.error); });
  window.addEventListener("unhandledrejection", (event) => keepFailure(event.reason));
}

export const composed = (told: string, facts: string) => [told.trim(), facts.trim() && `\`\`\`\n${facts.trim().replace(/```/g, "'''")}\n\`\`\``].filter(Boolean).join("\n\n");

/** The page of GitHub to write a report, already filled in. The person reads it there again and publishes it. A long one loses its end, which is the oldest. */
export function issue(title: string, text: string): string {
  const first = [...title.trim().split("\n")[0]];
  const short = first.length > 80 ? `${first.slice(0, 80).join("")}…` : first.join("");
  const address = (body: string) => `${ISSUES}?${new URLSearchParams({ title: short, body })}`;
  let letters = [...text];
  if (address(text).length <= LONGEST) return address(text);
  while (address(`${letters.join("")}\n…\n\`\`\``).length > LONGEST) letters = letters.slice(0, Math.floor(letters.length * 0.95));
  return address(`${letters.join("")}\n…\n\`\`\``);
}
