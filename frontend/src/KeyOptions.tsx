import { keyName, type Key, type Mode } from "./music";

export function KeyOptions() {
  return (["major", "minor"] as const).flatMap((mode) => Array.from({ length: 12 }, (_, tonic) => (
    <option key={mode + tonic} value={`${tonic} ${mode}`}>{keyName({ tonic, mode })}</option>
  )));
}

export function readKey(value: string): Key {
  const [tonic, mode] = value.split(" ");
  return { tonic: Number(tonic), mode: mode as Mode };
}
