import { useEffect, useRef, useState, type ReactNode } from "react";
import { chordName, countEqual, keyAt, keyName, lastAtOrBefore, moveChords, noteNames, otherNames, parseBeat, QUALITIES, QUALITY_ORDER, replaceAll, same, shortlist, type Chord, type Key, type KeyChange, type Named } from "./music";
import { KeyOptions, readKey } from "./KeyOptions";
import { getOptions } from "./api";
import { Sign } from "./Sign";
import { playChord, playChords } from "./sound";
import { tr } from "./translate";

interface Props {
  songId: string; transpose: number; beats: number; beat: number; chords: Chord[]; keys: KeyChange[];
  onChange: (chords: Chord[]) => void; onPut: (...added: Chord[]) => void; onSplit: () => void; onClose: () => void;
  /** What belongs to the song and not to one of its versions. The jazz version has none, and puts its proposals there as `children`. */
  song?: { opensBar: boolean; onKey: (key: Key | null) => void; onConfirm: () => void; onOpenBar: () => void };
  children?: ReactNode;
}

export function Editor({ songId, transpose, beats, beat, chords, keys, song, onChange, onPut, onSplit, onClose, children }: Props) {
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

  // On a touch screen this would open the keyboard over the sheet every time. In the jazz version the proposals come first.
  const ready = song !== undefined;
  useEffect(() => {
    if (!ready || !matchMedia("(pointer: fine)").matches) return;
    input.current?.focus({ preventScroll: true });
    input.current?.select();
  }, [ready]);
  useEffect(() => { setText(name); }, [name]);
  useEffect(() => {
    if (!ready) return; // they are what the recording may say, which the jazz version leaves behind
    let stale = false;
    getOptions(songId, beat, end).then((found) => { if (!stale) setLikeliest(moveChords(found, transpose)); }, (reason: Error) => { if (!stale) setFailed(reason.message); });
    return () => { stale = true; };
  }, [ready, songId, transpose, beat, end]);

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
    <aside className="editor" aria-label={tr(song ? "Corregir acorde" : "Acorde de la versión jazz")}>
      <form onSubmit={(e) => { e.preventDefault(); submit(); }}>
        <label className="typed">{tr(written ? "Acorde" : half ? "Segundo acorde del pulso" : "Añadir acorde aquí")}
          <input ref={input} value={text} onChange={(e) => setText(e.target.value)} spellCheck={false} autoComplete="off" aria-invalid={!typed} />
        </label>
        <button className="primary" disabled={!typed}>{tr(written ? "Cambiar" : "Añadir")}</button>
        <button type="button" disabled={!typed} onClick={listen}>{tr("Escuchar")}</button>
        {song && written?.doubtful && <button type="button" onClick={song.onConfirm}>{tr("Está bien así")}</button>}
        {written && beat > 0 && <button type="button" onClick={() => onChange(chords.filter((c) => c !== written))}>{tr("Quitar")}</button>}
        {!half && !chords.some((c) => c.beat === beat + 0.5) && <button type="button" onClick={onSplit}>{tr("Partir el pulso en dos")}</button>}
        {song && !half && !song.opensBar && <button type="button" onClick={song.onOpenBar}>{tr("Empezar compás aquí")}</button>}
        {song && !half && (
          <label title={tr("Corrige cómo se escriben las notas. Para mover la canción, usa el botón del tono, arriba")}>{tr("Tonalidad desde aquí")}
            <select value={change ? `${change.tonic} ${change.mode}` : ""} onChange={(e) => song.onKey(e.target.value ? readKey(e.target.value) : null)}>
              {beat > 0 && <option value="">{tr("Sigue en {key}", { key: keyName(keyAt(keys, beat - 1)) })}</option>}
              <KeyOptions />
            </select>
          </label>
        )}
        {equal > 1 && (
          <label className="check">
            <input type="checkbox" checked={everywhere} onChange={(e) => setEverywhere(e.target.checked)} />
            {tr("Cambiar los {n} acordes {chord} de la canción", { n: equal, chord: name })}
          </label>
        )}
        <button type="button" className="close" onClick={onClose}>{tr("Cerrar")}</button>
        {song && written?.doubtful && <p className="doubt"><Sign of="?" /> {tr("La app no está segura de este acorde. Cámbialo o pulsa “Está bien así”.")}</p>}
        {!typed && <p className="hint" role="status">{tr(half ? "Escribe un acorde como Bbm7, C7b9 o F/A." : "Escribe un acorde como Bbm7, C7b9 o F/A, o dos para repartir el pulso: Bb/D Eb.")}</p>}
      </form>
      {children}
      <div className="choices">
        {song && <div className="row" role="group" aria-label={tr("Los acordes más probables aquí")}>
          <span className="kind">{tr("Quizá")}</span>
          {likeliest
            ? shortlist(original, likeliest).map((option) => (
              <button key={chordName(option, key)} type="button" aria-pressed={same(option, shown)} onClick={() => apply(option)}>{chordName(option, key)}</button>
            ))
            : <span className="wait" role="status">{failed || tr("Buscando otras opciones. La primera vez en cada canción tarda un poco.")}</span>}
        </div>}
        {others.length > 0 && (
          <div className="row" role="group" aria-label={tr("Otros nombres para este acorde")}>
            <span className="kind">{tr("O bien")}</span>
            {others.map((other) => (
              <button key={chordName(other, key)} type="button" onClick={() => apply(other)}>{chordName(other, key)}</button>
            ))}
          </div>
        )}
        <div className="row" role="group" aria-label={tr("Nota")}>
          <span className="kind">{tr("Nota")}</span>
          {names.map((n, root) => (
            <button key={n} type="button" aria-pressed={shown.root === root}
              onClick={() => apply({ root, quality: shown.root === null ? "maj" : shown.quality, bass: null })}>{n}</button>
          ))}
          <button type="button" aria-pressed={shown.root === null} onClick={() => apply({ root: null, quality: "N", bass: null })}>N.C.</button>
        </div>
        {shown.root !== null && (
          <>
            <div className="row" role="group" aria-label={tr("Tipo")}>
              <span className="kind">{tr("Tipo")}</span>
              {QUALITY_ORDER.map((quality) => (
                <button key={quality} type="button" aria-pressed={shown.quality === quality}
                  onClick={() => apply({ root: shown.root, quality, bass: shown.bass })}>{QUALITIES[quality][0] || tr("mayor")}</button>
              ))}
            </div>
            <div className="row" role="group" aria-label={tr("Bajo")}>
              <span className="kind">{tr("Bajo")}</span>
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
