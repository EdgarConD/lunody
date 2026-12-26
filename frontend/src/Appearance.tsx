import { useState } from "react";
import { Menu } from "./Menu";

const CHOICES = { system: "Como el dispositivo", light: "Claro", dark: "Oscuro" };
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
export function Appearance() {
  const [choice, setChoice] = useState(chosen);

  function choose(next: Choice) {
    chosen = next;
    setChoice(next);
    try { localStorage.setItem("appearance", next); } catch { /* private browsing: not remembered */ }
    paint();
  }

  return (
    <Menu label="Apariencia" className="appearance"
      icon={<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5" /><path d="M12 3.5a8.5 8.5 0 0 1 0 17z" /></svg>}>
      {(close) => (Object.keys(CHOICES) as Choice[]).map((one) => (
        <button key={one} aria-pressed={one === choice} onClick={() => { choose(one); close(); }}>{CHOICES[one]}</button>
      ))}
    </Menu>
  );
}
