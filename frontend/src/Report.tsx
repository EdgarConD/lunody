import { useEffect, useRef, useState } from "react";
import { version } from "../package.json";
import { getReport } from "./api";
import { Dialog } from "./Dialog";
import { composed, issue, mayReport, pageFailures } from "./reporting";
import { tr } from "./translate";

/** What failed, with the way to tell whoever can mend it when the person can do nothing about it. */
export function Failed({ text, report }: { text: string; report: (about: string) => void }) {
  return <p className="error" role="alert">{text}{mayReport(text) && <> <button onClick={() => report(text)}>{tr("Reportar un problema")}</button></>}</p>;
}

/** The report, whole and open to changes, before it goes anywhere. `about` is what the app had just said, if anything. */
export function Report({ about, close }: { about: string; close: () => void }) {
  const [told, setTold] = useState("");
  const [facts, setFacts] = useState("");
  const [copied, setCopied] = useState(false);
  const whole = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    const page = [about && `On screen: ${about}`, `Page ${version}, ${navigator.userAgent}`, ...pageFailures()].filter(Boolean).join("\n");
    getReport().catch(() => "The program does not answer").then((program) => setFacts(`${program}\n\n${page}`));
  }, [about]);
  const text = composed(told, facts);
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
    } catch { // from other devices the page comes by http, where browsers do not lend the clipboard
      const box = whole.current!;
      const before = box.value;
      box.value = text;
      box.select();
      const done = document.execCommand("copy");
      box.value = before;
      if (!done) return;
    }
    setCopied(true);
  }
  return (
    <Dialog title={tr("Reportar un problema")} close={close}>
      <div className="fields report">
        <label>{tr("Qué pasó y qué estabas haciendo")}
          <textarea data-safe rows={3} value={told} onChange={(e) => { setTold(e.target.value); setCopied(false); }} />
        </label>
        <label>{tr("Lo que la app añade")}
          <textarea ref={whole} className="facts" rows={7} value={facts} spellCheck={false} onChange={(e) => { setFacts(e.target.value); setCopied(false); }} />
        </label>
        <p>{tr("No lleva tus canciones, y puedes borrar lo que quieras. Harmoscope no envía nada por su cuenta: el reporte sale solo si lo publicas en GitHub, donde cualquiera puede leerlo y hace falta una cuenta gratuita.")}</p>
        <div className="confirm">
          <a className="button primary" href={issue(told || about, text)} target="_blank" rel="noreferrer">{tr("Continuar en GitHub")}</a>
          <button onClick={() => void copy()}>{copied ? tr("Copiado") : tr("Copiar el reporte")}</button>
          <button onClick={close}>{tr("Cerrar")}</button>
        </div>
      </div>
    </Dialog>
  );
}
