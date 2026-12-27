import { Component, useEffect, useState, type ReactNode } from "react";
import { version as own } from "../package.json";
import { getVersion } from "./api";
import { keepFailure } from "./reporting";
import { Report } from "./Report";
import { tr } from "./translate";

/** Whether the server is older than this page, newer, or the same. A server from before 0.14.1 has no version to give. */
export function compare(server: string | null, page: string): "older" | "newer" | "same" {
  if (server === null) return "older";
  const [a, b] = [server, page].map((v) => v.split(".").map(Number));
  const step = a.map((n, i) => n - b[i]).find((n) => n !== 0) ?? 0;
  return step < 0 ? "older" : step > 0 ? "newer" : "same";
}

function Screen({ title, children }: { title: string; children: ReactNode }) {
  return <main className="stopped" role="alert"><h2>{title}</h2>{children}</main>;
}

/** An update replaces the page at once, but the program only when it starts again. Together they would misunderstand each other. */
export function SameVersion({ children }: { children: ReactNode }) {
  const [server, setServer] = useState<"older" | "newer" | "same">("same");
  useEffect(() => {
    const check = () => {
      if (document.visibilityState === "visible") getVersion().then((found) => setServer(compare(found, own)), () => undefined);
    };
    check();
    document.addEventListener("visibilitychange", check);
    return () => document.removeEventListener("visibilitychange", check);
  }, []);
  if (server === "same") return children;
  return (
    <Screen title={tr(server === "older" ? "Falta reiniciar Harmoscope" : "Hay una versión nueva")}>
      <p>{tr(server === "older"
        ? "Se actualizó mientras estaba abierto. En la computadora, cierra todas las ventanas de Harmoscope y ábrelo otra vez. Después recarga esta página."
        : "Harmoscope se actualizó en la computadora. Recarga esta página para usar la versión nueva.")}</p>
      <p>{tr("Tus canciones siguen guardadas.")}</p>
      <button className="primary" onClick={() => location.reload()}>{tr("Recargar")}</button>
    </Screen>
  );
}

/** A failure while drawing would leave the page empty. This says what happened and gives a way out. */
export class Guard extends Component<{ children: ReactNode }, { failure: string | null; reporting: boolean }> {
  state = { failure: null, reporting: false };

  static getDerivedStateFromError(error: unknown) {
    return { failure: error instanceof Error ? error.message : String(error) };
  }

  componentDidCatch(error: unknown) { keepFailure(error); }

  render() {
    if (this.state.failure === null) return this.props.children;
    return (
      <Screen title={tr("Esta pantalla falló")}>
        <p>{tr("Tus canciones siguen guardadas. Recarga la página. Si vuelve a pasar, cierra Harmoscope en la computadora, ábrelo otra vez y recarga.")}</p>
        <div className="confirm">
          <button className="primary" onClick={() => location.reload()}>{tr("Recargar")}</button>
          <button onClick={() => { location.hash = ""; location.reload(); }}>{tr("Ir a Canciones")}</button>
          <button onClick={() => this.setState({ reporting: true })}>{tr("Reportar un problema")}</button>
        </div>
        <p className="detail">{tr("Detalle del error: {error}", { error: this.state.failure })}</p>
        {this.state.reporting && <Report about="" close={() => this.setState({ reporting: false })} />}
      </Screen>
    );
  }
}
