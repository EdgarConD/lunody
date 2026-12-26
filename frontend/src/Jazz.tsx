import { Menu } from "./Menu";
import { chordName, keyAt, lastAtOrBefore, secondsAt, type Change, type Chord, type KeyChange, type Plan } from "./music";
import { playChords } from "./sound";

/** How much the jazz version changes, and what it found in the song. */
export function Answers({ plan, kept, boldBars }: { plan: Plan | null; kept: number[]; boldBars: string }) {
  if (!plan) return <p role="status">Preparando la versión jazz. La primera vez escucha antes la voz.</p>;
  const used = plan.changes.filter((c) => !kept.includes(c.beat)).length;
  return (
    <>
      <p>{used} de {plan.changes.length} cambios en uso. En pausa, toca un acorde subrayado para oírlo o dejar el original.</p>
      <Menu label="Análisis" className="analysis">
        {() => (
          <>
            <dl>
              {plan.answers.map(({ question, answer }) => <div key={question}><dt>{question}</dt><dd>{answer}</dd></div>)}
              <div><dt>¿Qué cambia “Más atrevida”?</dt><dd>{boldBars ? `${boldBars.includes(",") ? "Los compases" : "El compás"} ${boldBars}.` : "En esta canción, nada."}</dd></div>
            </dl>
            <p>Los acordes sobre fondo rojo pueden chocar con la voz.</p>
          </>
        )}
      </Menu>
    </>
  );
}

interface Props {
  beat: number; plan: Plan; chords: Chord[]; keys: KeyChange[]; beats: number[]; kept: number[];
  onKeep: (kept: number[]) => void; onClose: () => void;
}

export function Proposal({ beat, plan, chords, keys, beats, kept, onKeep, onClose }: Props) {
  const key = keyAt(keys, beat);
  const here = plan.changes.filter((c) => c.beat <= beat && beat < c.end);
  const original = plan.base[lastAtOrBefore(plan.base, beat, (c) => c.beat)];
  const names = (list: Chord[]) => list.map((c) => chordName(c, key)).join("  ");

  /** The chords in their own time, and then the one they lead to. */
  function listen(change: Change, list: Chord[]) {
    const starts = [...list.map((c) => Math.max(c.beat, change.beat)), change.end];
    const at = (b: number) => secondsAt(beats, b, beats[beats.length - 1] + 1);
    const next = chords.find((c) => c.beat >= change.end);
    playChords([
      ...list.map((chord, i) => ({ chord, seconds: Math.min(2, at(starts[i + 1]) - at(starts[i])) })),
      ...(next ? [{ chord: next, seconds: 1.8 }] : []),
    ]);
  }

  return (
    <aside className="editor" aria-label="Propuesta de jazz">
      {here.map((change) => {
        const off = kept.includes(change.beat);
        return (
          <div className="proposal" key={change.beat}>
            <p><b>{chordName(original, key)} → {names(change.chords)}</b>{change.why}{change.clash && <strong className="clash">{change.clash.text} Escúchalo y, si no te suena bien, deja el original.</strong>}</p>
            <button onClick={() => listen(change, [original])}>Oír original</button>
            <button onClick={() => listen(change, change.chords)}>Oír propuesta</button>
            <button className={off ? "primary" : ""} onClick={() => onKeep(off ? kept.filter((b) => b !== change.beat) : [...kept, change.beat])}>
              {off ? "Usar la propuesta" : "Dejar el original"}
            </button>
          </div>
        );
      })}
      <div className="proposal">
        <p>
          {here.length === 0 && `${chordName(original, key)} se queda como está. `}
          {original.doubtful && "Este acorde está por revisar: confírmalo en Original, porque la propuesta parte de él."}
        </p>
        <button className="close" onClick={onClose}>Cerrar</button>
      </div>
    </aside>
  );
}
