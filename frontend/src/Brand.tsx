/** The rabbit of the app, in a box of 64 by 64. pdf.py, tools/icon.py and the programs that open the app draw the same one. */
export function Rabbit() {
  return (
    <svg viewBox="0 0 64 64" aria-hidden="true">
      {[22, 42].map((x) => (
        <g key={x} transform={`rotate(${x < 32 ? -9 : 9} ${x} 40)`}>
          <rect className="fur" x={x < 32 ? 15.5 : 34.5} y="4" width="14" height="38" rx="7" />
          <rect className="inner" x={x < 32 ? 19.6 : 38.6} y="10" width="5.8" height="24" rx="2.9" />
        </g>
      ))}
      <ellipse className="fur" cx="32" cy="45" rx="18" ry="15" />
      <g className="face">
        <circle cx="25.5" cy="43" r="2.5" stroke="none" />
        <circle cx="38.5" cy="43" r="2.5" stroke="none" />
        <path d="M29.5 49.5Q32 52 34.5 49.5" fill="none" strokeWidth="2.2" strokeLinecap="round" />
      </g>
    </svg>
  );
}

/** The name and its mark. */
export function Brand() {
  return <p><Rabbit />lunody</p>;
}
