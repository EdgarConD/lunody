import { tr, type Text } from "./translate";

export type Format = "pdf" | "text" | "midi";
const FORMATS: [format: Format, name: Text, use: Text][] = [
  ["pdf", "PDF", "Para leer o imprimir"], ["text", "Texto", "Para editar en el Bloc de notas"], ["midi", "MIDI", "La melodía de la voz"],
];

interface Props {
  /** Whether the song has lyrics, or null while it is not known. Then the program tells. */
  sung: boolean | null;
  withLyrics: boolean; onLyrics: (on: boolean) => void; onSave: (format: Format, withLyrics: boolean) => void;
}

/** What the song can be saved as. The PDF can carry the lyrics, if the song has them. */
export function ExportChoice({ sung, withLyrics, onLyrics, onSave }: Props) {
  const carried = withLyrics && sung !== false;
  return (
    <div className="formats">
      {FORMATS.map(([format, name, use]) => (
        <button key={format} title={tr(use)} onClick={() => onSave(format, format === "pdf" && carried)}>{tr(name)}</button>
      ))}
      <label className="check" title={sung === false ? tr("Esta canción todavía no tiene letra") : undefined}>
        <input type="checkbox" checked={carried} disabled={sung === false} onChange={(e) => onLyrics(e.target.checked)} />
        {tr("PDF con la letra")}
      </label>
    </div>
  );
}
