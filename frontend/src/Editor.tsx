import { useEffect, useRef, useState } from "react";
import { chordName, countEqual, keyAt, keyName, lastAtOrBefore, moveChords, noteNames, otherNames, parseBeat, QUALITIES, QUALITY_ORDER, replaceAll, same, shortlist, type Chord, type Key, type KeyChange, type Named } from "./music";
import { KeyOptions, readKey } from "./KeyOptions";
import { getOptions } from "./api";
import { Sign } from "./Sign";
import { playChord, playChords } from "./sound";

interface Props {
  songId: string; transpose: number; beats: number; beat: number; chords: Chord[]; keys: KeyChange[]; opensBar: boolean;
  onKey: (key: Key | null) => void; onChange: (chords: Chord[]) => void; onPut: (...added: Chord[]) => void; onSplit: () => void; onConfirm: () => void; onOpenBar: () => void; onClose: () => void;
}

export function Editor({ songId, transpose, beats, beat, chords, keys, opensBar, onKey, onChange, onPut, onSplit, onConfirm, onOpenBar, onClose }: Props) {
  const key = keyAt(keys, beat);
  const names = noteNames(key);
  const change = keys.find((k) => k.beat === beat);
  const written = chords.find((c) => c.beat === beat);
  const sounding = chords.length && chords[0].beat <= beat ? chords[lastAtOrBefore(chords, beat, (c) => c.beat)] : undefined;
  const shown: Chord = written ?? { ...(sounding ?? { root: 0, quality: "maj", bass: null }), beat, doubtful: false };
  const [text, setText] = useState(chordName(shown, key));
  const [everywhere, setEverywhere] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const half = beat % 1 !== 0;
  const read = parseBeat(text);
  const typed = half && read?.length === 2 ? null : read; // half a beat is the shortest a chord can last
  const equal = written ? countEqual(chords, written) : 0;
  const name = chordName(shown, key);
  const others = otherNames(shown);
  // These stay in place while someone tries them one after another, so they start from the chord first found here.
  const [original] = useState(shown);
  const [end] = useState(chords.find((c) => c.beat > beat)?.beat ?? beats);
  const [likeliest, setLikeliest] = useState<Named[] | null>(null);
  const [failed, setFailed] = useState("");

  // On a touch screen this would open the keyboard over the sheet every time.
  useEffect(() => {
    if (!matchMedia("(pointer: fine)").matches) return;
    input.current?.focus({ preventScroll: true });
    input.current?.select();
  }, []);
  useEffect(() => { setText(name); }, [name]);
  useEffect(() => {
    let stale = false;
    getOptions(songId, beat, end).then((found) => { if (!stale) setLikeliest(moveChords(found, transpose)); }, (reason: Error) => { if (!stale) setFailed(reason.message); });
    return () => { stale = true; };
  }, [songId, transpose, beat, end]);

  function apply(next: Pick<Chord, "root" | "quality" | "bass">) {
    if (everywhere && written) onChange(replaceAll(chords, written, next));
    else onPut({ ...next, beat, doubtful: false });
    playChord(next);
  }

  function submit() {
    if (!typed) return;
    const [first, second] = typed;
    if (!second) return apply(first);
    onPut({ ...first, beat, doubtful: false }, { ...second, beat: beat + 0.5, doubtful: false });
    listen();
  }

  const listen = () => typed && playChords(typed.map((chord) => ({ chord, seconds: typed.length === 2 ? 0.8 : 1.8 })));

  return (
    <aside className="editor" aria-label="Corregir acorde">
      <form onSubmit={(e) => { e.preventDefault(); submit(); }}>
        <label className="typed">{written ? "Acorde" : half ? "Segundo acorde del pulso" : "Añadir acorde aquí"}
          <input ref={input} value={text} onChange={(e) => setText(e.target.value)} spellCheck={false} autoComplete="off" aria-invalid={!typed} />
        </label>
        <button className="primary" disabled={!typed}>{written ? "Cambiar" : "Añadir"}</button>
        <button type="button" disabled={!typed} onClick={listen}>Escuchar</button>
        {written?.doubtful && <button type="button" onClick={onConfirm}>Está bien así</button>}
        {written && beat > 0 && <button type="button" onClick={() => onChange(chords.filter((c) => c !== written))}>Quitar</button>}
        {!half && !chords.some((c) => c.beat === beat + 0.5) && <button type="button" onClick={onSplit}>Partir el pulso en dos</button>}
        {!half && !opensBar && <button type="button" onClick={onOpenBar}>Empezar compás aquí</button>}
        {!half && beat > 0 && (
          <label>Tonalidad desde aquí
            <select value={change ? `${change.tonic} ${change.mode}` : ""} onChange={(e) => onKey(e.target.value ? readKey(e.target.value) : null)}>
              <option value="">Sigue en {keyName(keyAt(keys, beat - 1))}</option>
              <KeyOptions />
            </select>
          </label>
        )}
        {equal > 1 && (
          <label className="check">
            <input type="checkbox" checked={everywhere} onChange={(e) => setEverywhere(e.target.checked)} />
            Cambiar los {equal} acordes {name} de la canción
          </label>
        )}
        <button type="button" className="close" onClick={onClose}>Cerrar</button>
        {written?.doubtful && <p className="doubt"><Sign of="?" /> La app no está segura de este acorde. Cámbialo o pulsa “Está bien así”.</p>}
        {!typed && <p className="hint" role="status">Escribe un acorde como Bbm7, C7b9 o F/A{half ? "" : ", o dos para repartir el pulso: Bb/D Eb"}.</p>}
      </form>
      <div className="choices">
        <div className="row" role="group" aria-label="Los acordes más probables aquí">
          <span className="kind">Quizá</span>
          {likeliest
            ? shortlist(original, likeliest).map((option) => (
              <button key={chordName(option, key)} type="button" aria-pressed={same(option, shown)} onClick={() => apply(option)}>{chordName(option, key)}</button>
            ))
            : <span className="wait" role="status">{failed || "Buscando otras opciones. La primera vez en cada canción tarda un poco."}</span>}
        </div>
        {others.length > 0 && (
          <div className="row" role="group" aria-label="Otros nombres para este acorde">
            <span className="kind">O bien</span>
            {others.map((other) => (
              <button key={chordName(other, key)} type="button" onClick={() => apply(other)}>{chordName(other, key)}</button>
            ))}
          </div>
        )}
        <div className="row" role="group" aria-label="Nota">
          <span className="kind">Nota</span>
          {names.map((n, root) => (
            <button key={n} type="button" aria-pressed={shown.root === root}
              onClick={() => apply({ root, quality: shown.root === null ? "maj" : shown.quality, bass: null })}>{n}</button>
          ))}
          <button type="button" aria-pressed={shown.root === null} onClick={() => apply({ root: null, quality: "N", bass: null })}>N.C.</button>
        </div>
        {shown.root !== null && (
          <>
            <div className="row" role="group" aria-label="Tipo">
              <span className="kind">Tipo</span>
              {QUALITY_ORDER.map((quality) => (
                <button key={quality} type="button" aria-pressed={shown.quality === quality}
                  onClick={() => apply({ root: shown.root, quality, bass: shown.bass })}>{QUALITIES[quality][0] || "mayor"}</button>
              ))}
            </div>
            <div className="row" role="group" aria-label="Bajo">
              <span className="kind">Bajo</span>
              {names.map((n, bass) => (
                <button key={n} type="button" aria-pressed={(shown.bass ?? shown.root) === bass}
                  onClick={() => apply({ root: shown.root, quality: shown.quality, bass: bass === shown.root ? null : bass })}>{n}</button>
              ))}
            </div>
          </>
        )}
      </div>
    </aside>
  );
}
