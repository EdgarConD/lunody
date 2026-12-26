/** The two marks a chord can carry: "?" when the app is not sure of it, "!" when it may clash with the voice. */
export function Sign({ of }: { of: "?" | "!" }) {
  return <span className={`sign${of === "!" ? " clash" : ""}`} aria-hidden="true">{of}</span>;
}
