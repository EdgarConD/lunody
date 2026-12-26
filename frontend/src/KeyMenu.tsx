import { Menu } from "./Menu";
import { keyName, moveKeys, noteNames, type KeyChange } from "./music";

/** Down five and up six semitones reach the twelve keys, each by its shortest way. */
const DISTANCES = Array.from({ length: 12 }, (_, i) => i - 5);

const signed = (by: number) => (by > 0 ? `+${by}` : `−${-by}`);

/** Moves the whole song to another key. `keys` are the ones that sound now, `by` semitones away from the recording. */
export function KeyMenu({ keys, by, onChange }: { keys: KeyChange[]; by: number; onChange: (by: number) => void }) {
  const names = keys.map(keyName).filter((name, i, all) => name !== all[i - 1]);
  return (
    <Menu label={by ? `Tono ${signed(by)}` : "Tono"} className={`key${by ? " moved" : ""}`}>
      {() => (
        <>
          <p><b>Cambiar de tono</b> Se mueven los acordes, la voz y la grabación.</p>
          <div className="keys" role="group" aria-label="Tono de la canción">
            {DISTANCES.map((distance) => {
              const [key] = moveKeys(keys.slice(0, 1), distance - by);
              return (
                <button key={distance} aria-pressed={distance === by} aria-label={`${keyName(key)}, ${distance ? `${signed(distance)} semitonos` : "original"}`} onClick={() => onChange(distance)}>
                  <b>{noteNames(key)[key.tonic]}{key.mode === "minor" && "m"}</b>{distance ? signed(distance) : "original"}
                </button>
              );
            })}
          </div>
          {names.length > 1 && <p>Cambia de tonalidad: {names.slice(0, 5).join(", ")}{names.length > 5 && "…"}</p>}
        </>
      )}
    </Menu>
  );
}
