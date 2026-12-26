export type Format = "pdf" | "text" | "midi";
const FORMATS: [format: Format, name: string, use: string][] = [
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
    <>
      <div className="line-of">
        {FORMATS.map(([format, name, use]) => (
          <button key={format} title={use} onClick={() => onSave(format, format === "pdf" && carried)}>{name}</button>
        ))}
      </div>
      <label className="check">
        <input type="checkbox" checked={carried} disabled={sung === false} onChange={(e) => onLyrics(e.target.checked)} />
        PDF con la letra
      </label>
      {sung === false && <small>Esta canción todavía no tiene letra.</small>}
    </>
  );
}
