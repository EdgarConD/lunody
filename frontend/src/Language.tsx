import { Menu } from "./Menu";
import { chooseTongue, tagOf, TONGUES, tr, useTongue, type Tongue } from "./translate";

const names = Object.entries(TONGUES) as [Tongue, string][];

/** The same choice in one line, inside another menu. */
export function LanguageChoice() {
  const now = useTongue();
  return (
    <div className="segments" role="group" aria-label={tr("Idioma")}>
      {names.map(([one, name]) => <button key={one} lang={tagOf(one)} aria-pressed={one === now} onClick={() => chooseTongue(one)}>{name}</button>)}
    </div>
  );
}

export function Language() {
  const now = useTongue();
  return (
    <Menu label={tr("Idioma")} className="choice"
      icon={<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5" /><path d="M3.5 12h17M12 3.5c-5 5.2-5 11.8 0 17M12 3.5c5 5.2 5 11.8 0 17" /></svg>}>
      {(close) => names.map(([one, name]) => (
        <button key={one} lang={tagOf(one)} aria-pressed={one === now} onClick={() => { chooseTongue(one); close(); }}>{name}</button>
      ))}
    </Menu>
  );
}
