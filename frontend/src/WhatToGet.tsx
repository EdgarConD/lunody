import { useEffect, useState } from "react";
import type { Wants } from "./adding";
import { getModels } from "./api";
import { Dialog } from "./Dialog";
import { sizeOf } from "./lyrics";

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
    <Dialog title={count > 1 ? `¿Qué quieres de estas ${count} canciones?` : count ? "¿Qué quieres de esta canción?" : "¿Qué quieres de cada canción que añadas?"} close={close}>
      {count > 0 && <p className="about">{names.slice(0, 3).join(", ")}{count > 3 && ` y ${count - 3} más`}</p>}
      <div className="wants">
        <label>
          <input type="checkbox" checked disabled />
          <b>Acordes</b><span>alrededor de 1 minuto</span>
          <small>Siempre se buscan, porque la hoja, la voz y la letra se apoyan en ellos.</small>
        </label>
        <label>
          <input type="checkbox" checked={chosen.voice} onChange={(e) => setChosen({ ...chosen, voice: e.target.checked })} />
          <b>Voz</b><span>unos segundos</span>
          <small>Qué nota canta en cada momento. Para la vista Voz y para cantar en Karaoke.</small>
        </label>
        <label>
          <input type="checkbox" checked={chosen.lyrics} onChange={(e) => setChosen({ ...chosen, lyrics: e.target.checked })} />
          <b>Letra</b><span>de 1 a 3 minutos</span>
          <small>Para verla debajo de los compases y en Karaoke. Usa unos 3 GB de memoria mientras trabaja{missing > 0 && ` y antes descarga ${sizeOf(missing)}, una sola vez`}.</small>
        </label>
      </div>
      <p>{count > 1 ? "Los tiempos son por canción. " : ""}Lo que no elijas se puede pedir después, dentro de la canción.</p>
      <label className="check">
        <input type="checkbox" checked={again} onChange={(e) => setAgain(e.target.checked)} />
        Hacer siempre lo mismo, sin preguntar
      </label>
      <div className="confirm">
        <button className="primary" data-safe onClick={() => onAnswer(chosen, again)}>{count ? "Empezar" : "Guardar"}</button>
        <button onClick={close}>Cancelar</button>
      </div>
    </Dialog>
  );
}
