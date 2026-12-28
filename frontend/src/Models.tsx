import { useEffect, useState } from "react";
import { getModels, type Installed, type Model } from "./api";
import { Dialog } from "./Dialog";
import { sizeOf } from "./lyrics";
import { tr } from "./translate";

const room = (bytes: number) => (bytes < 1e6 ? `${(bytes / 1e6).toFixed(1)} MB` : sizeOf(bytes));
const total = (models: Model[]) => models.reduce((sum, model) => sum + model.size, 0);

function state({ here, size }: Model): string {
  return here === size ? tr("Instalado") : here ? tr("Descargado a medias, {size}", { size: room(here) }) : tr("Sin descargar");
}

function Group({ title, about, folder, models }: { title: string; about: string; folder: string; models: Model[] }) {
  return (
    <section>
      <h3>{title} <span>{sizeOf(total(models))}</span></h3>
      <p>{about}</p>
      <ul>
        {models.map((model) => (
          <li key={model.name}>
            <h4>{model.use}</h4>
            <p className="size"><b>{room(model.size)}</b> {state(model)}</p>
            <p>{model.what}</p>
            <p className="source">{model.link ? <a href={model.link} target="_blank" rel="noreferrer">{model.name}</a> : model.name}{tr(", de {by}. Licencia {licence}.", { by: model.by, licence: model.licence })}</p>
            {model.note && <p className="source">{model.note}</p>}
          </li>
        ))}
      </ul>
      {models.some((model) => model.here) && <p className="source">{tr("Están en")} <code>{folder}</code></p>}
    </section>
  );
}

/** What the app installs to listen to music, so nobody has to guess what is on their computer. */
export function Models({ close }: { close: () => void }) {
  const [found, setFound] = useState<Installed | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { getModels().then(setFound, (reason: Error) => setError(reason.message)); }, []);
  return (
    <Dialog title={tr("Modelos y créditos")} close={close}>
      <div className="models">
        <p>{tr("Son los programas entrenados que escuchan tus canciones. Todos trabajan en la computadora donde está Lunody, sin enviar tu música a internet.")}</p>
        {error && <p className="error" role="alert">{error}</p>}
        {found && (
          <>
            <Group title={tr("Vienen con la app")} about={tr("Se instalan junto con ella y hacen falta para usarla.")} folder={found.folders.app} models={found.models.filter((m) => !m.optional)} />
            <Group title={tr("Solo para la letra")} about={tr("Se descargan una vez, cuando pides la letra. Sin ellos, todo lo demás funciona igual.")} folder={found.folders.fetched} models={found.models.filter((m) => m.optional)} />
            <p className="after">{tr("Las licencias MIT y Apache 2.0 permiten usar y compartir los modelos gratis, también con fines comerciales, si se conserva su aviso.")}</p>
            <p>{tr("La app también instala otras cosas que no son modelos: ffmpeg, para abrir audio y video; bibliotecas de Python como onnxruntime, que pone en marcha los modelos; y grabaciones de instrumentos, con las que suenan los acordes.")}</p>
            <section>
              <h3>{tr("Sonidos y tipografías")}</h3>
              <p>{tr("El piano de cola es Salamander Grand Piano, de Alexander Holm. Licencia CC BY 3.0. Los demás instrumentos salen del banco FluidR3, de Frank Wen. Licencia MIT.")}</p>
              <p>{tr("Las letras de la app y del PDF son Archivo, Fredoka y Noto Sans, con licencia OFL, y DejaVu. El texto de todas las licencias viene en la carpeta \"licenses\" de Lunody.")}</p>
            </section>
          </>
        )}
        <div className="confirm"><button data-safe onClick={close}>{tr("Cerrar")}</button></div>
      </div>
    </Dialog>
  );
}
