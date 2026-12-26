import { useEffect, useState } from "react";
import type { Wants } from "./adding";
import { getModels } from "./api";
import { Dialog } from "./Dialog";
import { sizeOf } from "./lyrics";
import { joined, plural, tr } from "./translate";

interface Props {
  /** The songs that wait for the answer. With none, it is only to change what is remembered. */
  names: string[]; wants: Wants; always: boolean; onAnswer: (wants: Wants, always: boolean) => void; close: () => void;
}

/** What to get out of the songs that are being added, once for all of them. */
export function WhatToGet({ names, wants, always, onAnswer, close }: Props) {
  const [chosen, setChosen] = useState(wants);
  const [again, setAgain] = useState(always);
  const [missing, setMissing] = useState(0); // bytes of the models of the lyrics
  useEffect(() => {
    getModels().then(({ models }) => setMissing(models.reduce((sum, m) => sum + (m.optional ? Math.max(0, m.size - m.here) : 0), 0)), () => undefined);
  }, []);
  const count = names.length;
  return (
    <Dialog title={count ? plural(count, "¿Qué quieres de esta canción?", "¿Qué quieres de estas {n} canciones?") : tr("¿Qué quieres de cada canción que añadas?")} close={close}>
      {count > 0 && <p className="about">{count > 3 ? tr("{songs} y {n} más", { songs: names.slice(0, 3).join(tr(", ")), n: count - 3 }) : names.join(tr(", "))}</p>}
      <div className="wants">
        <label>
          <input type="checkbox" checked disabled />
          <b>{tr("Acordes")}</b><span>{tr("alrededor de 1 minuto")}</span>
          <small>{tr("Siempre se buscan, porque la hoja, la voz y la letra se apoyan en ellos.")}</small>
        </label>
        <label>
          <input type="checkbox" checked={chosen.voice} onChange={(e) => setChosen({ ...chosen, voice: e.target.checked })} />
          <b>{tr("Voz")}</b><span>{tr("unos segundos")}</span>
          <small>{tr("Qué nota canta en cada momento. Para la vista Voz y para cantar con el micrófono.")}</small>
        </label>
        <label>
          <input type="checkbox" checked={chosen.lyrics} onChange={(e) => setChosen({ ...chosen, lyrics: e.target.checked })} />
          <b>{tr("Letra")}</b><span>{tr("de 1 a 3 minutos")}</span>
          <small>{joined(tr("Para verla con los acordes y al cantar."), missing > 0 ? tr("Usa unos 3 GB de memoria mientras trabaja y antes descarga {size}, una sola vez.", { size: sizeOf(missing) }) : tr("Usa unos 3 GB de memoria mientras trabaja."))}</small>
        </label>
      </div>
      <p>{joined(count > 1 && tr("Los tiempos son por canción."), tr("Lo que no elijas se puede pedir después, dentro de la canción."))}</p>
      <label className="check">
        <input type="checkbox" checked={again} onChange={(e) => setAgain(e.target.checked)} />
        {tr("Hacer siempre lo mismo, sin preguntar")}
      </label>
      <div className="confirm">
        <button className="primary" data-safe onClick={() => onAnswer(chosen, again)}>{tr(count ? "Empezar" : "Guardar")}</button>
        <button onClick={close}>{tr("Cancelar")}</button>
      </div>
    </Dialog>
  );
}
