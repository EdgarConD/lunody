import { useState } from "react";
import { Bunny } from "./Bunny";
import { Dialog } from "./Dialog";
import { chordName, chosen, jazzChords, keyAt, lastAtOrBefore, pulseName, secondsAt, type Answer, type Bar, type Chord, type KeyChange, type Level, type Option, type Choice, type JazzEdit, type Plan } from "./music";
import { Sign, Star } from "./Sign";
import { playChords } from "./sound";
import { joined, plural, tr, type Text } from "./translate";

const LEVELS: { level: Level; name: Text; means: Text }[] = [
  { level: 1, name: "Conservador", means: "Solo añade séptimas, sextas y novenas a los acordes que ya están. La armonía y el bajo siguen igual." },
  { level: 2, name: "Jazz", means: "Añade además acordes de paso y dominantes que llevan al acorde siguiente, y mueve los acordes largos. La canción se reconoce, con más movimiento." },
  { level: 3, name: "Atrevido", means: "Añade además colores tensos, con notas de fuera de la tonalidad. Se notan mucho y pueden cambiar el carácter de la canción." },
];

export function LevelChoice({ level, onChange }: { level: Level; onChange: (level: Level) => void }) {
  return (
    <select className="level" aria-label={tr("Nivel de la versión jazz")} value={level} onChange={(e) => onChange(Number(e.target.value) as Level)}>
      {LEVELS.map((l) => <option key={l.level} value={l.level}>{l.level}. {tr(l.name)}</option>)}
    </select>
  );
}

function Reply({ question, answer, places = [], level, onGo }: Answer & { level: Level; onGo: (beat: number) => void }) {
  return (
    <div>
      <dt>{question}</dt>
      <dd>
        {answer}
        {places.length > 0 && (
          <details>
            <summary>{plural(places.length, "Ver el lugar", "Ver los {n} lugares")}</summary>
            <p className="places">
              {places.map((p) => (
                <button key={`${p.beat} ${p.name}`} onClick={() => onGo(p.beat)}>
                  <b>{p.bar}</b> {p.name}{p.level > level && <small> {tr("nivel {n}", { n: p.level })}</small>}
                </button>
              ))}
            </p>
          </details>
        )}
      </dd>
    </div>
  );
}

/** What the marks on the sheet mean and how many there are. */
export function Legend({ changed, clashing, ideas }: { changed: number; clashing: number; ideas: number }) {
  return (
    <p className="legend">
      <span><b className="changed">{tr("Subrayado")}</b> {tr("cambia el original ({n})", { n: changed })}</span>
      {clashing > 0 && <span><Sign of="!" /> {tr("puede chocar con la voz ({n})", { n: clashing })}</span>}
      {ideas > 0 && <span><Star /> {tr("una idea para probar ({n})", { n: ideas })}</span>}
    </p>
  );
}

/** What the jazz version found in the song, and what each level does. */
export function Analysis({ plan, level, onGo, close }: { plan: Plan; level: Level; onGo: (beat: number) => void; close: () => void }) {
  return (
    <Dialog title={tr("Análisis")} close={close}>
      <div className="analysis">
        {[{ title: tr("Cómo es la canción"), found: plan.answers.filter((a) => !a.places) }, { title: tr("Qué se le puede hacer"), found: plan.answers.filter((a) => a.places) }].map(({ title, found }) => (
          <section key={title}>
            <h3>{title}</h3>
            <dl>{found.map((a) => <Reply key={a.question} {...a} level={level} onGo={(beat) => { close(); onGo(beat); }} />)}</dl>
          </section>
        ))}
        <h3>{tr("Niveles")}</h3>
        <dl>
          {LEVELS.map((l) => <div key={l.level}><dt>{tr(l.level === level ? "Nivel {n}, {name} (en uso)" : "Nivel {n}, {name}", { n: l.level, name: tr(l.name).toLowerCase() })}</dt><dd>{tr(l.means)}</dd></div>)}
        </dl>
      </div>
      <div className="confirm"><button onClick={close}>{tr("Cerrar")}</button></div>
    </Dialog>
  );
}

interface Props {
  beat: number; plan: Plan; chords: Chord[]; keys: KeyChange[]; beats: number[]; bars: Bar[]; kept: number[]; picks: Choice[]; edits: JazzEdit[];
  onGo: (beat: number) => void; onChoose: (kept: number[], picks: Choice[], edits: JazzEdit[]) => void;
}

/** Where the box has little room, what opens would stay below. */
const intoView = (opened: HTMLElement | null) => opened?.scrollIntoView({ block: "nearest" });

/** The place that rules on a beat: what it can become, and, behind the star, what to expect from the chosen option. What the person wrote there themselves goes first. */
export function Proposal({ beat, plan, chords, keys, beats, bars, kept, picks, edits, onGo, onChoose }: Props) {
  const key = keyAt(keys, beat);
  const placeAt = (b: number) => plan.changes.filter((c) => c.beat <= b && b < c.end).pop();
  const place = placeAt(beat);
  const original = plan.base[lastAtOrBefore(plan.base, place?.beat ?? beat, (c) => c.beat)];
  const names = (list: Chord[]) => list.map((c) => chordName(c, key)).join(" – ");
  const proposed = jazzChords(plan, kept, picks);
  // Without a place, what rules is the chord that sounds here, up to the next one.
  const at = place?.beat ?? proposed[lastAtOrBefore(proposed, beat, (c) => c.beat)]?.beat ?? beat;
  const end = place?.end ?? proposed.find((c) => c.beat > beat)?.beat ?? beats.length;
  const mine = edits.filter((e) => e.beat >= at && e.beat < end && placeAt(e.beat) === place);
  const use = place && !mine.length && !kept.includes(place.beat) ? chosen(place, picks) : null;
  // The explanation is of what sounds here. Where the original was kept, or something of one's own, it is of the first proposal, by its name.
  const about = use ?? place?.options[0];
  const [explained, setExplained] = useState(false);
  // An idea comes on top of what the other places made of this chord, so the way back is to that.
  const rest = !place ? proposed : place.optional ? jazzChords(plan, [...kept, place.beat], picks) : plan.base;
  const without = rest[lastAtOrBefore(rest, at, (c) => c.beat)];
  const next = plan.base.find((c) => c.beat > original.beat)?.beat ?? beats.length;
  const near = plan.changes.filter((c) => c !== place && c.beat >= original.beat && c.beat < next);
  const spot = (b: number) => { const { first, number } = bars[lastAtOrBefore(bars, b, (one) => one.first)]; return { number, pulse: pulseName(b, first) }; };

  /** The chords in their own time, and then the one they lead to. */
  function listen(from: number, end: number, list: Chord[]) {
    const starts = [...list.map((c) => Math.max(c.beat, from)), end];
    const seconds = (b: number) => secondsAt(beats, b, beats[beats.length - 1] + 1);
    const next = chords.find((c) => c.beat >= end);
    playChords([
      ...list.map((chord, i) => ({ chord, seconds: Math.min(2, seconds(starts[i + 1]) - seconds(starts[i])) })),
      ...(next ? [{ chord: next, seconds: 1.8 }] : []),
    ]);
  }

  function choose(option: Option | null) {
    listen(at, option?.end ?? end, option?.chords ?? [without]);
    const left = edits.filter((e) => !mine.includes(e));
    if (!place) return mine.length ? onChoose(kept, picks, left) : undefined;
    if (option === use && !mine.length) return;
    const others = kept.filter((b) => b !== place.beat);
    if (!option && !place.optional) onChoose([...others, place.beat], picks, left);
    else onChoose(others, [...picks.filter((p) => p.beat !== place.beat), ...(!option || !place.optional && option === place.options[0] ? [] : [{ beat: place.beat, option: option.id }])], left);
  }

  return (
    <div className="proposal">
      {place && <div className="idea" key={place.beat}><Bunny mood="peeks" /></div>}
      <p className="where">
        <b>{tr("Compás {bar}, {pulse}", { bar: spot(beat).number, pulse: spot(beat).pulse })}</b>
        {near.length > 0 && (
          <span className="near">
            {tr("En este acorde también:")}
            {near.map((c) => <button key={c.beat} onClick={() => onGo(c.beat)}>{spot(c.beat).number !== spot(at).number ? tr("compás {bar}, {pulse}", { bar: spot(c.beat).number, pulse: spot(c.beat).pulse }) : spot(c.beat).pulse}</button>)}
          </span>
        )}
        {!place && <span>{tr("En este nivel no hay propuestas aquí, pero puedes poner tu propio acorde.")}</span>}
        {place && original.doubtful && <span><Sign of="?" /> {tr("El original está por revisar: confírmalo en Original, porque la propuesta parte de él.")}</span>}
      </p>
      {(place || mine.length > 0) && (
        <div className="row" role="group" aria-label={tr("Propuestas para este lugar")}>
          {mine.length > 0 && <button aria-pressed="true" onClick={() => listen(at, end, chords.filter((c) => c.beat >= at && c.beat < end))}>{mine.map((e) => (e.chord ? chordName(e.chord, key) : tr("sin acorde"))).join(" – ")} <small>{tr("tuyo")}</small></button>}
          <button aria-pressed={!use && !mine.length} onClick={() => choose(null)}>{chordName(without, key)} <small>{tr(!place ? "como estaba" : place.optional ? "sin cambiar" : "original")}</small></button>
          {place?.options.map((option, i) => (
            <button key={option.id} aria-pressed={option === use} className={option.clash ? "rubs" : ""} onClick={() => choose(option)}>
              {names(option.chords)}{i === 0 && !place.optional && place.options.length > 1 && <small> {tr("recomendado")}{option.clash && tr(", ").trimEnd()}</small>}{option.clash && <small> <Sign of="!" /> {tr("puede chocar")}</small>}
            </button>
          ))}
          {place && <button className="reasons" aria-expanded={explained} title={tr("Por qué se propone")} onClick={() => setExplained(!explained)}><Star /> {tr("Análisis")}</button>}
        </div>
      )}
      {about && explained && (
        <div className="logic" ref={intoView}>
          <p>{joined(
            tr(place?.optional ? "Aquí no hace falta cambiar nada; son ideas por si quieres probar." : "Toca una propuesta para oírla y usarla, o pon tu propio acorde."),
            tr("Solo cambia la versión jazz."),
          )}</p>
          {!use && <h3>{names(about.chords)}</h3>}
          <dl>
            <div><dt>{tr("Por qué")}</dt><dd>{about.why}</dd></div>
            {about.voice && <div><dt>{tr("Con la voz")}</dt><dd>{about.clash && <strong>{about.clash.text}{tr(" ")}</strong>}{about.voice}</dd></div>}
            {about.link && <div><dt>{tr("Cómo enlaza")}</dt><dd>{about.link}</dd></div>}
            <div><dt>{tr("Qué se oye")}</dt><dd>{about.effect}</dd></div>
            {about.limits && <div><dt>{tr("Ten en cuenta")}</dt><dd>{about.limits}</dd></div>}
          </dl>
        </div>
      )}
    </div>
  );
}
