import { Menu } from "./Menu";
import { keyName, moveKeys, noteNames, type KeyChange } from "./music";
import { tr } from "./translate";

/** Down five and up six semitones reach the twelve keys, each by its shortest way. */
const DISTANCES = Array.from({ length: 12 }, (_, i) => i - 5);

const signed = (by: number) => (by > 0 ? `+${by}` : `−${-by}`);

const short = (key: KeyChange) => `${noteNames(key)[key.tonic]}${key.mode === "minor" ? "m" : ""}`;

/** Moves the whole song to another key. `keys` are the ones that sound now, `by` semitones away from the recording. Its button says the key the song is in. */
export function KeyMenu({ keys, by, onChange }: { keys: KeyChange[]; by: number; onChange: (by: number) => void }) {
  const names = keys.map(keyName).filter((name, i, all) => name !== all[i - 1]);
  return (
    <Menu label={by ? tr("Tono: {key}, {by}", { key: keyName(keys[0]), by: signed(by) }) : tr("Tono: {key}", { key: keyName(keys[0]) })} text={<span>{short(keys[0])}{by !== 0 && <small>{signed(by)}</small>}</span>} className={`key${by ? " moved" : ""}`}>
      {() => (
        <>
          <p><b>{tr("Cambiar de tono")}</b> {tr("Se mueven los acordes, la voz y la grabación.")}</p>
          <div className="keys" role="group" aria-label={tr("Tono de la canción")}>
            {DISTANCES.map((distance) => {
              const [key] = moveKeys(keys.slice(0, 1), distance - by);
              return (
                <button key={distance} aria-pressed={distance === by} aria-label={distance ? tr("{key}, {by} semitonos", { key: keyName(key), by: signed(distance) }) : tr("{key}, original", { key: keyName(key) })} onClick={() => onChange(distance)}>
                  <b>{short(key)}</b>{distance ? signed(distance) : tr("original")}
                </button>
              );
            })}
          </div>
          {names.length > 1 && <p>{tr("Cambia de tonalidad: {keys}", { keys: names.slice(0, 5).join(tr(", ")) + (names.length > 5 ? "…" : "") })}</p>}
        </>
      )}
    </Menu>
  );
}
