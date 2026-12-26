/** The name and its mark: a lens over a chord progression. pdf.py draws the same one. */
export function Brand() {
  return (
    <p>
      <svg viewBox="0 0 64 64" aria-hidden="true">
        <path className="under" d="M12 41.2V37H20V29H28V21H36V33H44V25H52V41.2A22 22 0 0 1 12 41.2Z" />
        <g className="steps">
          {[37, 29, 21, 33, 25].map((y, i) => <rect key={i} className={i === 2 ? "peak" : undefined} x={12 + i * 8} y={y} width="8" height="7" />)}
        </g>
        <circle className="lens" cx="32" cy="32" r="23" />
      </svg>
      harmoscope
    </p>
  );
}
