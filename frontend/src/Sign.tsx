/** The two marks a chord can carry: "?" when the app is not sure of it, "!" when it may clash with the voice. */
export function Sign({ of }: { of: "?" | "!" }) {
  return <span className={`sign${of === "!" ? " clash" : ""}`} aria-hidden="true">{of}</span>;
}

/** The mark of an idea to try. It says nothing about the chord, so it goes beside the number of the bar. */
export const Star = () => (
  <svg className="star" viewBox="4 5 56 54" aria-hidden="true"><path d="M32 8L39.3 23.9L56.7 26L43.9 37.9L47.3 55L32 46.5L16.7 55L20.1 37.9L7.3 26L24.7 23.9Z" /></svg>
);
