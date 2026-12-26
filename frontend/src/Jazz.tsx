import { Menu } from "./Menu";
import { chordName, chosen, jazzChords, keyAt, lastAtOrBefore, secondsAt, type Answer, type Bar, type Chord, type KeyChange, type Level, type Option, type Choice, type Plan } from "./music";
import { Sign } from "./Sign";
import { playChords } from "./sound";

const LEVELS: { level: Level; name: string; means: string }[] = [
  { level: 1, name: "Conservador", means: "Solo añade séptimas, sextas y novenas a los acordes que ya están. La armonía y el bajo siguen igual." },
  { level: 2, name: "Jazz", means: "Añade además acordes de paso y dominantes que llevan al acorde siguiente, y mueve los acordes largos. La canción se reconoce, con más movimiento." },
  { level: 3, name: "Atrevido", means: "Añade además colores tensos, con notas de fuera de la tonalidad. Se notan mucho y pueden cambiar el carácter de la canción." },
];

export function LevelChoice({ level, onChange }: { level: Level; onChange: (level: Level) => void }) {
  return (
    <select className="level" aria-label="Nivel de la versión jazz" value={level} onChange={(e) => onChange(Number(e.target.value) as Level)}>
      {LEVELS.map((l) => <option key={l.level} value={l.level}>{l.level}. {l.name}</option>)}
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
            <summary>{places.length === 1 ? "Ver el lugar" : `Ver los ${places.length} lugares`}</summary>
            <p className="places">
              {places.map((p) => (
                <button key={`${p.beat} ${p.name}`} onClick={() => onGo(p.beat)}>
                  <b>{p.bar}</b> {p.name}{p.level > level && <small> nivel {p.level}</small>}
                </button>
              ))}
            </p>
          </details>
        )}
      </dd>
    </div>
  );
}

/** What the marks on the sheet mean, how many there are, and what the jazz version found in the song. */
export function Answers({ plan, used, level, onGo }: { plan: Plan | null; used: Option[]; level: Level; onGo: (beat: number) => void }) {
  if (!plan) return <p role="status">Preparando la versión jazz. La primera vez escucha antes la voz.</p>;
  const clashes = used.filter((option) => option.clash).length;
  return (
    <>
      <p className="legend">
        <span><b className="changed">Subrayado</b> cambia el original ({used.length})</span>
        {clashes > 0 && <span><Sign of="!" /> puede chocar con la voz ({clashes})</span>}
        <span className="how">Toca uno en pausa</span>
      </p>
      <Menu label="Análisis" className="analysis">
        {(close) => (
          <>
            {[{ title: "Cómo es la canción", found: plan.answers.filter((a) => !a.places) }, { title: "Qué se le puede hacer", found: plan.answers.filter((a) => a.places) }].map(({ title, found }) => (
              <section key={title}>
                <h3>{title}</h3>
                <dl>{found.map((a) => <Reply key={a.question} {...a} level={level} onGo={(beat) => { close(); onGo(beat); }} />)}</dl>
              </section>
            ))}
            <h3>Niveles</h3>
            <dl>
              {LEVELS.map((l) => <div key={l.level}><dt>Nivel {l.level}, {l.name.toLowerCase()}{l.level === level && " (en uso)"}</dt><dd>{l.means}</dd></div>)}
            </dl>
          </>
        )}
      </Menu>
    </>
  );
}

interface Props {
  beat: number; plan: Plan; chords: Chord[]; keys: KeyChange[]; beats: number[]; bars: Bar[]; kept: number[]; picks: Choice[];
  onGo: (beat: number) => void; onChoose: (kept: number[], picks: Choice[]) => void; onClose: () => void;
}

/** The place that rules on a beat: what it can become, and what to expect from the chosen option. */
export function Proposal({ beat, plan, chords, keys, beats, bars, kept, picks, onGo, onChoose, onClose }: Props) {
  const key = keyAt(keys, beat);
  const place = plan.changes.filter((c) => c.beat <= beat && beat < c.end).pop();
  const original = plan.base[lastAtOrBefore(plan.base, place?.beat ?? beat, (c) => c.beat)];
  const names = (list: Chord[]) => list.map((c) => chordName(c, key)).join(" – ");
  const at = place?.beat ?? beat;
  const use = place && !kept.includes(place.beat) ? chosen(place, picks) : null;
  // An idea comes on top of what the other places made of this chord, so the way back is to that.
  const rest = place?.optional ? jazzChords(plan, [...kept, place.beat], picks) : plan.base;
  const without = rest[lastAtOrBefore(rest, at, (c) => c.beat)];
  const next = plan.base.find((c) => c.beat > original.beat)?.beat ?? beats.length;
  const near = plan.changes.filter((c) => c !== place && c.beat >= original.beat && c.beat < next);
  const spot = (b: number) => { const { first, number } = bars[lastAtOrBefore(bars, b, (one) => one.first)]; return { number, pulse: `pulso ${Math.floor(b) - first + 1}${b % 1 ? " y medio" : ""}` }; };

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
    if (!place) return;
    listen(place.beat, option?.end ?? place.end, option?.chords ?? [without]);
    if (option === use) return;
    const others = kept.filter((b) => b !== place.beat);
    if (!option && !place.optional) onChoose([...others, place.beat], picks);
    else onChoose(others, [...picks.filter((p) => p.beat !== place.beat), ...(!option || !place.optional && option === place.options[0] ? [] : [{ beat: place.beat, option: option.id }])]);
  }

  return (
    <aside className="editor proposal" aria-label="Propuesta de jazz">
      <p className="where">
        <b>Compás {spot(at).number}, {spot(at).pulse}</b>
        {place?.optional ? "Aquí no hace falta cambiar nada; son ideas por si quieres probar." : place ? "Toca un acorde para oírlo y usarlo." : `${chordName(original, key)} se queda como está en este nivel.`}
        {original.doubtful && " El original está por revisar: confírmalo en Original, porque la propuesta parte de él."}
      </p>
      <button className="close" onClick={onClose}>Cerrar</button>
      {place && (
        <>
          <div className="row" role="group" aria-label="Qué acorde usar aquí">
            <button aria-pressed={!use} onClick={() => choose(null)}>{chordName(without, key)} <small>{place.optional ? "sin cambiar" : "original"}</small></button>
            {place.options.map((option, i) => (
              <button key={option.id} aria-pressed={option === use} className={option.clash ? "rubs" : ""} onClick={() => choose(option)}>
                {names(option.chords)}{i === 0 && !place.optional && place.options.length > 1 && <small> recomendado{option.clash && ","}</small>}{option.clash && <small> <Sign of="!" /> puede chocar</small>}
              </button>
            ))}
          </div>
          {use ? (
            <dl>
              <div><dt>Por qué</dt><dd>{use.why}</dd></div>
              {use.voice && <div><dt>Con la voz</dt><dd>{use.clash && <strong>{use.clash.text} </strong>}{use.voice}</dd></div>}
              {use.link && <div><dt>Cómo enlaza</dt><dd>{use.link}</dd></div>}
              <div><dt>Qué se oye</dt><dd>{use.effect}</dd></div>
              {use.limits && <div><dt>Ten en cuenta</dt><dd>{use.limits}</dd></div>}
            </dl>
          ) : !place.optional && <p className="where">Aquí suena el acorde original de la canción.</p>}
        </>
      )}
      {near.length > 0 && (
        <p className="near">
          En este acorde también:
          {near.map((c) => <button key={c.beat} onClick={() => onGo(c.beat)}>{spot(c.beat).number !== spot(at).number && `compás ${spot(c.beat).number}, `}{spot(c.beat).pulse}</button>)}
        </p>
      )}
    </aside>
  );
}
