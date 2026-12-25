import { useEffect, useRef, useState } from "react";
import { chordName, countEqual, keyAt, keyName, lastAtOrBefore, noteNames, otherNames, parseChord, QUALITIES, QUALITY_ORDER, replaceAll, type Chord, type Key, type KeyChange } from "./music";
import { KeyOptions, readKey } from "./KeyOptions";
import { playChord } from "./sound";

interface Props {
  beat: number; chords: Chord[]; keys: KeyChange[]; opensBar: boolean;
  onKey: (key: Key | null) => void; onChange: (chords: Chord[]) => void; onPut: (chord: Chord) => void; onConfirm: () => void; onOpenBar: () => void; onClose: () => void;
}

export function Editor({ beat, chords, keys, opensBar, onKey, onChange, onPut, onConfirm, onOpenBar, onClose }: Props) {
  const key = keyAt(keys, beat);
  const names = noteNames(key);
  const change = keys.find((k) => k.beat === beat);
  const written = chords.find((c) => c.beat === beat);
  const sounding = chords.length && chords[0].beat <= beat ? chords[lastAtOrBefore(chords, beat, (c) => c.beat)] : undefined;
  const shown: Chord = written ?? { ...(sounding ?? { root: 0, quality: "maj", bass: null }), beat, doubtful: false };
  const [text, setText] = useState(chordName(shown, key));
  const [everywhere, setEverywhere] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const typed = parseChord(text);
  const equal = written ? countEqual(chords, written) : 0;
  const name = chordName(shown, key);
  const others = otherNames(shown);

  // On a touch screen this would open the keyboard over the sheet every time.
  useEffect(() => {
    if (!matchMedia("(pointer: fine)").matches) return;
    input.current?.focus({ preventScroll: true });
    input.current?.select();
  }, []);
  useEffect(() => { setText(name); }, [name]);

  function apply(next: Pick<Chord, "root" | "quality" | "bass">) {
    if (everywhere && written) onChange(replaceAll(chords, written, next));
    else onPut({ ...next, beat, doubtful: false });
    playChord(next);
  }

  return (
    <aside className="editor" aria-label="Corregir acorde">
      <form onSubmit={(e) => { e.preventDefault(); if (typed) apply(typed); }}>
        <label className="typed">{written ? "Acorde" : "Añadir acorde aquí"}
          <input ref={input} value={text} onChange={(e) => setText(e.target.value)} spellCheck={false} autoComplete="off" aria-invalid={!typed} />
        </label>
        <button className="primary" disabled={!typed}>{written ? "Cambiar" : "Añadir"}</button>
        <button type="button" disabled={!typed} onClick={() => typed && playChord(typed)}>Escuchar</button>
        {written?.doubtful && <button type="button" onClick={onConfirm}>Está bien así</button>}
        {written && beat > 0 && <button type="button" onClick={() => onChange(chords.filter((c) => c !== written))}>Quitar</button>}
        {!opensBar && <button type="button" onClick={onOpenBar}>Empezar compás aquí</button>}
        {beat > 0 && (
          <label>Tonalidad desde aquí
            <select value={change ? `${change.tonic} ${change.mode}` : ""} onChange={(e) => onKey(e.target.value ? readKey(e.target.value) : null)}>
              <option value="">Sigue en {keyName(keyAt(keys, beat - 1))}</option>
              <KeyOptions />
            </select>
          </label>
        )}
        <button type="button" className="close" onClick={onClose}>Cerrar</button>
        {!typed && <p className="hint" role="status">Escribe un acorde como Bbm7, C7b9 o F/A.</p>}
      </form>
      {equal > 1 && (
        <label className="check">
          <input type="checkbox" checked={everywhere} onChange={(e) => setEverywhere(e.target.checked)} />
          Cambiar los {equal} acordes {name} de la canción
        </label>
      )}
      <div className="choices">
        {others.length > 0 && (
          <fieldset aria-label="Otros nombres para este acorde">
            <legend>O bien</legend>
            {others.map((other) => (
              <button key={chordName(other, key)} type="button" onClick={() => apply(other)}>{chordName(other, key)}</button>
            ))}
          </fieldset>
        )}
        <fieldset>
          <legend>Nota</legend>
          {names.map((n, root) => (
            <button key={n} type="button" aria-pressed={shown.root === root}
              onClick={() => apply({ root, quality: shown.root === null ? "maj" : shown.quality, bass: null })}>{n}</button>
          ))}
          <button type="button" aria-pressed={shown.root === null} onClick={() => apply({ root: null, quality: "N", bass: null })}>N.C.</button>
        </fieldset>
        {shown.root !== null && (
          <>
            <fieldset>
              <legend>Tipo</legend>
              {QUALITY_ORDER.map((quality) => (
                <button key={quality} type="button" aria-pressed={shown.quality === quality}
                  onClick={() => apply({ root: shown.root, quality, bass: shown.bass })}>{QUALITIES[quality][0] || "mayor"}</button>
              ))}
            </fieldset>
            <fieldset>
              <legend>Bajo</legend>
              {names.map((n, bass) => (
                <button key={n} type="button" aria-pressed={(shown.bass ?? shown.root) === bass}
                  onClick={() => apply({ root: shown.root, quality: shown.quality, bass: bass === shown.root ? null : bass })}>{n}</button>
              ))}
            </fieldset>
          </>
        )}
      </div>
    </aside>
  );
}
