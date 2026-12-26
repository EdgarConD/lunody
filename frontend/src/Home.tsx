import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore, type DragEvent } from "react";
import { AddLinks, Added } from "./AddLinks";
import { choose, dropped, fromFile, fromLink, queue } from "./adding";
import { getAddresses, listSongs, lookForCovers, redetect, type SongSummary } from "./api";
import { Appearance } from "./Appearance";
import { COLUMNS, matches, ordered, ORDERS, savedChoice, saveChoice, VIEWS, type Order, type View } from "./library";
import { Models } from "./Models";
import { ConfirmDelete, ConfirmRedetect, EarlierVersions, EditDetails } from "./SongActions";
import { SongCard, type Action } from "./SongCard";

export { clock } from "./library";

const ICONS: Record<View, string> = { cards: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z", rows: "M4 5h3v3H4zM9 5h11v3H9zM4 10.5h3v3H4zM9 10.5h11v3H9zM4 16h3v3H4zM9 16h11v3H9z" };

export function Home({ notice }: { notice: string }) {
  const [songs, setSongs] = useState<SongSummary[] | null>(null);
  const [linking, setLinking] = useState(false);
  const [listing, setListing] = useState(false);
  const [error, setError] = useState("");
  const [over, setOver] = useState(false);
  const [addresses, setAddresses] = useState<string[]>([]);
  const [search, setSearch] = useState("");
  const [order, setOrder] = useState(() => savedChoice<Order>("order", ORDERS, "recent"));
  const [view, setView] = useState(() => savedChoice<View>("view", VIEWS, "cards"));
  const [asked, setAsked] = useState<{ id: string; action: Action } | null>(null);
  const [fresh, setFresh] = useState<string[]>([]);
  const input = useRef<HTMLInputElement>(null);
  const folder = useRef<HTMLInputElement>(null);
  const adding = useSyncExternalStore(queue.subscribe, queue.read);

  const fail = useCallback((reason: Error) => setError(reason.message), []);
  const refresh = useCallback(() => listSongs().then(setSongs, fail), [fail]);

  useEffect(() => { getAddresses().then(setAddresses, () => undefined); }, []);
  useEffect(() => {
    listSongs().then((found) => {
      setSongs(found);
      if (found.some((s) => s.cover === null)) lookForCovers().then(setSongs, () => undefined);
    }, fail);
  }, [fail]);

  // A song can also be listening because another device asked for it.
  const listening = songs?.some((s) => s.listening) ?? false;
  useEffect(() => {
    if (!listening) return;
    const timer = setInterval(() => void listSongs().then(setSongs, () => undefined), 3000);
    return () => clearInterval(timer);
  }, [listening]);

  const shown = useMemo(() => ordered((songs ?? []).filter((s) => matches(s, search)), order), [songs, search, order]);

  // Each song shows as soon as it is ready. A song added on its own opens, unless the person went to another meanwhile.
  const { now, added, total } = adding;
  const before = useRef(now);
  useEffect(() => {
    const finished = before.current && !now;
    before.current = now;
    if (!added.length) return;
    if (finished && total === 1) {
      queue.clear();
      location.hash = added[0].id;
    } else void refresh();
  }, [now, added, total, refresh]);

  function add(files: File[]) {
    if (!files.length) return;
    setError("");
    const { fresh, known } = choose(files, [...songs ?? [], ...queue.pending()]);
    if (fresh.length || known) queue.add(fresh.map(fromFile), known);
    else setError("Ahí no hay ningún audio ni video.");
  }

  function sortBy(next: Order) {
    setOrder(next);
    saveChoice("order", next);
  }

  function see(next: View) {
    setView(next);
    saveChoice("view", next);
  }

  function hearAgain(id: string) {
    setAsked(null);
    setError("");
    setSongs((all) => all && all.map((s) => (s.id === id ? { ...s, listening: true } : s)));
    redetect(id).then(() => setFresh((all) => [...all, id]), fail).finally(() => void refresh());
  }

  const dropping = {
    onDragOver: (e: DragEvent) => { e.preventDefault(); setOver(true); },
    onDragLeave: (e: DragEvent) => { if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setOver(false); },
    onDrop: (e: DragEvent) => { e.preventDefault(); setOver(false); void dropped(e.dataTransfer).then(add); },
  };
  const drop = (
    <div className={`drop${over ? " over" : ""}${now ? " working" : ""}`}>
      <div className="staff" aria-hidden="true"><i /><i /><i /><i /></div>
      {now ? (
        <>
          <p role="status">
            {total > 1 && <strong>{adding.done + 1} de {total}. </strong>}
            {now.link ? "Descargando y buscando los acordes de " : "Buscando los acordes de "}<b>{now.name}</b>.{total > 1 ? "" : " Suele tardar menos de un minuto."}
          </p>
          {total > adding.done + 1 && <button onClick={queue.stop}>Terminar con esta</button>}
        </>
      ) : (
        <>
          <button className="primary" onClick={() => input.current?.click()}>Elegir archivos</button>
          <p className="other">
            {"webkitdirectory" in HTMLInputElement.prototype && <button onClick={() => folder.current?.click()}>Carpeta</button>}
            <button onClick={() => setLinking(true)}>Enlace</button>
          </p>
          <p className="or">o suéltalos aquí</p>
        </>
      )}
      <input ref={input} type="file" accept="audio/*,video/*,.mkv,.flac,.opus" multiple hidden
        onChange={(e) => { add([...e.target.files ?? []]); e.target.value = ""; }} />
      <input ref={folder} type="file" webkitdirectory="" hidden
        onChange={(e) => { add([...e.target.files ?? []]); e.target.value = ""; }} />
    </div>
  );
  // On the iPad itself there is nothing to connect.
  const network = addresses.length > 0 && !addresses.some((address) => address.includes(`//${location.hostname}:`)) && (
    <p className="network">En el iPad, con el mismo wifi, abre <b>{addresses.join(" o ")}</b></p>
  );
  const problem = (
    <>
      {(error || notice) && <p className="error" role="alert">{error || notice}</p>}
      <Added result={adding} close={queue.clear} />
    </>
  );
  const corner = <div className="corner"><button onClick={() => setListing(true)}>Modelos</button><Appearance /></div>;
  const models = listing && <Models close={() => setListing(false)} />;
  const links = linking && (
    <AddLinks start={adding.refused.flatMap((one) => one.link ?? [])} close={() => setLinking(false)}
      add={(found) => { setLinking(false); setError(""); queue.add(found.map(fromLink)); }} />
  );

  if (!songs?.length) {
    return (
      <main className="home" {...dropping}>
        <section className="open">
          <div className="brand"><p>Chord Maker</p>{corner}</div>
          <h1>Abre una canción y toca sus acordes</h1>
          {(songs || error) && drop}
          {network}
          {problem}
        </section>
        {links}
        {models}
      </main>
    );
  }

  const chosen = asked && songs.find((s) => s.id === asked.id);
  const answer = chosen && {
    song: chosen,
    close: () => setAsked(null),
    done: () => { setAsked(null); setFresh((all) => all.filter((id) => id !== chosen.id)); void refresh(); },
  };
  return (
    <main className="home" {...dropping}>
      <header className="shelf">
        <p>Chord Maker</p>
        <input type="search" aria-label="Buscar" placeholder="Buscar por título, artista o tonalidad" value={search} onChange={(e) => setSearch(e.target.value)} />
        {corner}
      </header>
      <section className="library">
        <div className="heading">
          <h1>Tus canciones</h1>
          <p>{search.trim() ? `${shown.length} de ${songs.length}` : songs.length}</p>
          <label>Ordenar por
            <select value={order} onChange={(e) => sortBy(e.target.value as Order)}>
              {Object.entries(ORDERS).map(([name, label]) => <option key={name} value={name}>{label}</option>)}
            </select>
          </label>
          <div className="views" role="group" aria-label="Ver como">
            {(Object.keys(VIEWS) as View[]).map((one) => (
              <button key={one} aria-pressed={one === view} aria-label={VIEWS[one]} title={VIEWS[one]} onClick={() => see(one)}>
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d={ICONS[one]} /></svg>
              </button>
            ))}
          </div>
        </div>
        {problem}
        <ul className={view}>
          {!search.trim() && <li className="card add">{drop}</li>}
          {view === "rows" && shown.length > 0 && (
            <li className="columns">
              <span aria-hidden="true">#</span>
              {COLUMNS.map((one) => <button key={one} aria-label={`Ordenar por ${ORDERS[one].toLowerCase()}`} aria-pressed={one === order} onClick={() => sortBy(one)}>{ORDERS[one]}</button>)}
            </li>
          )}
          {shown.map((s) => (
            <SongCard key={s.id} song={s} fresh={fresh.includes(s.id)} ask={(action) => { setError(""); setAsked({ id: s.id, action }); }} fail={setError} />
          ))}
        </ul>
        {shown.length === 0 && <p className="none">Ninguna canción coincide con "{search.trim()}". <button onClick={() => setSearch("")}>Ver todas</button></p>}
        {network}
      </section>
      {links}
      {models}
      {answer && asked.action === "details" && <EditDetails {...answer} />}
      {answer && asked.action === "redetect" && <ConfirmRedetect {...answer} start={() => hearAgain(chosen.id)} />}
      {answer && asked.action === "earlier" && <EarlierVersions {...answer} />}
      {answer && asked.action === "delete" && <ConfirmDelete {...answer} />}
    </main>
  );
}
