import { useState } from "react";
import { Menu } from "./Menu";
import { tr } from "./translate";

const CHOICES = { system: "Como el dispositivo", light: "Claro", dark: "Oscuro" } as const;
const SHORT = { ...CHOICES, system: "Automática" } as const;
type Choice = keyof typeof CHOICES;

const night = matchMedia("(prefers-color-scheme: dark)");

function saved(): Choice {
  try {
    const found = localStorage.getItem("appearance");
    return found === "light" || found === "dark" ? found : "system";
  } catch {
    return "system";
  }
}

let chosen = saved();

/** Puts the colors on the page. index.html does the same before the first paint, so it never flashes white. */
function paint() {
  const page = document.documentElement;
  page.dataset.theme = chosen === "system" ? (night.matches ? "dark" : "light") : chosen;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", getComputedStyle(page).getPropertyValue("--petrol").trim());
}

paint();
night.addEventListener("change", paint);

/** Light, dark, or whatever the device uses. Kept on each device. */
function useAppearance() {
  const [choice, setChoice] = useState(chosen);
  const choose = (next: Choice) => {
    chosen = next;
    setChoice(next);
    try { localStorage.setItem("appearance", next); } catch { /* private browsing: not remembered */ }
    paint();
  };
  return { choice, choose };
}

/** The same choice in one line, inside another menu. */
export function AppearanceChoice() {
  const { choice, choose } = useAppearance();
  return (
    <div className="segments" role="group" aria-label={tr("Apariencia")}>
      {(Object.keys(SHORT) as Choice[]).map((one) => <button key={one} aria-pressed={one === choice} onClick={() => choose(one)}>{tr(SHORT[one])}</button>)}
    </div>
  );
}

export function Appearance() {
  const { choice, choose } = useAppearance();
  return (
    <Menu label={tr("Apariencia")} className="choice"
      icon={<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5" /><path fill="currentColor" d="M12 3.5a8.5 8.5 0 0 1 0 17z" /></svg>}>
      {(close) => (Object.keys(CHOICES) as Choice[]).map((one) => (
        <button key={one} aria-pressed={one === choice} onClick={() => { choose(one); close(); }}>{tr(CHOICES[one])}</button>
      ))}
    </Menu>
  );
}
