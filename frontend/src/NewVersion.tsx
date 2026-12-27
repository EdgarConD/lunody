import { useEffect, useState } from "react";
import { getUpdate, type Update } from "./api";
import { tr } from "./translate";

const SKIPPED = "skipped-version";

function skipped(): string | null {
  try { return localStorage.getItem(SKIPPED); } catch { return null; }
}

/** Once each time the page loads, and not each time the person comes back from a song. */
let asked: Promise<Update> | null = null;

/** Says that a newer version was published. Whoever skips it hears nothing more until the next one. */
export function NewVersion() {
  const [found, setFound] = useState<Update | null>(null);
  useEffect(() => { (asked ??= getUpdate()).then(setFound, () => undefined); }, []);
  const version = found?.version;
  if (!version || version === skipped()) return null;
  function skip() {
    try { localStorage.setItem(SKIPPED, version!); } catch { /* private browsing: not remembered */ }
    asked = Promise.resolve({ ...found!, version: null });
    setFound(null);
  }
  return (
    <div className="added update" role="status">
      <p>{tr("Hay una versión nueva de Harmoscope, la {version}. Tus canciones y correcciones se conservan.", { version })}</p>
      <p className="confirm">
        <a className="button" href={found.page} target="_blank" rel="noreferrer">{tr("Ver y descargar")}</a>
        <button onClick={skip}>{tr("Omitir esta versión")}</button>
      </p>
    </div>
  );
}
