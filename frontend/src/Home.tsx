import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore, type DragEvent } from "react";
import { AddLinks, Added } from "./AddLinks";
import { choose, dropped, fromFile, fromLink, queue, savedWants, saveWants, type Wants } from "./adding";
import { askForMelody, dropTask, getAddresses, getPlace, getWork, hearLyrics, listSongs, lookForCovers, redetect, stopLyrics, type Place, type SongSummary } from "./api";
import { Appearance } from "./Appearance";
import { Brand } from "./Brand";
import { Bunny, moodFor } from "./Bunny";
import { Language } from "./Language";
import { COLUMNS, matches, ordered, ORDERS, savedChoice, saveChoice, VIEWS, type Order, type View } from "./library";
import { Models } from "./Models";
import { calm, GREETING, useShelf } from "./motion";
import { NewVersion } from "./NewVersion";
import { Failed, Report } from "./Report";
import { ChooseRedetect, ConfirmDelete, EarlierVersions, EditDetails, type Again } from "./SongActions";
import { SongCard, type Action } from "./SongCard";
import { tr, type Text } from "./translate";
import { RANK, useIdle } from "./turn";
import { useWork } from "./useWork";
import { WhatToGet } from "./WhatToGet";
import { partsOf, queued, type Item } from "./work";
import { WorkList } from "./WorkList";

export { clock } from "./library";

const ICONS: Record<View, string> = { cards: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z", rows: "M4 5h3v3H4zM9 5h11v3H9zM4 10.5h3v3H4zM9 10.5h11v3H9zM4 16h3v3H4zM9 16h11v3H9z" };

/** The songs as they were last seen, to show them at once on coming back from one. */
let seen: SongSummary[] | null = null;

/** What the library says of a song. */
export const inLibrary = (id: string) => seen?.find((song) => song.id === id);

/** Milliseconds without touching anything until the rabbit shows where to start. */
const QUIET = 3500;
/** What the rabbit takes to hop on a cover. */
const HOPS = 1500;

/** The address of the list of models and credits, which the program for Windows opens. */
export const MODELS = "#models";

/** The rabbit that receives whoever has no songs yet, with the name of the app. If nothing happens, it turns to the buttons. */
function Host({ busy }: { busy: Item | undefined }) {
  const idle = useIdle(QUIET);
  return <div className="host"><Bunny mood={busy ? moodFor(busy) : "greets"} turned={idle && !busy && !calm()} rank={RANK.host} hops /><p>lunody</p></div>;
}

export function Home({ notice }: { notice: string }) {
  const [songs, setSongs] = useState(seen);
  const [linking, setLinking] = useState(false);
  const [listing, setListing] = useState(location.hash === MODELS);
  const [{ wants, always }, setAnswer] = useState(savedWants);
  /** What waits to know what to get of it. Empty when the person only changes the answer. */
  const [asking, setAsking] = useState<{ files: File[]; links: string[]; known: number } | null>(null);
  const [error, setError] = useState("");
  /** What the app had just said when the person wanted to report it, or nothing if the report is closed. */
  const [report, setReport] = useState<string | null>(null);
  const [over, setOver] = useState(false);
  const [addresses, setAddresses] = useState<string[]>([]);
  const [place, setPlace] = useState<Place | null>(null);
  const [search, setSearch] = useState("");
  const [order, setOrder] = useState(() => savedChoice<Order>("order", ORDERS, "recent"));
  const [view, setView] = useState(() => savedChoice<View>("view", VIEWS, "cards"));
  const [asked, setAsked] = useState<{ id: string; action: Action } | null>(null);
  const [fresh, setFresh] = useState<string[]>([]);
  /** The song that was added on its own and opens in a moment. */
  const [opening, setOpening] = useState<string | null>(null);
  const [arrived, setArrived] = useState<string[]>([]);
  const list = useRef<HTMLUListElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const folder = useRef<HTMLInputElement>(null);
  const adding = useSyncExternalStore(queue.subscribe, queue.read);

  const fail = useCallback((reason: Error) => setError(reason.message), []);
  const refresh = useCallback(() => listSongs().then(setSongs, fail), [fail]);

  useEffect(() => { seen = songs; }, [songs]);
  useEffect(() => {
    if (!arrived.length) return;
    const back = setTimeout(() => setArrived([]), HOPS);
    return () => clearTimeout(back);
  }, [arrived]);
  useShelf(list, songs && songs.filter((s) => !s.listening).map((s) => s.id), view, setArrived);
  useEffect(() => {
    getAddresses().then(setAddresses, () => undefined);
    getPlace().then(setPlace, () => undefined);
  }, []);
  useEffect(() => {
    listSongs().then((found) => {
      setSongs(found);
      if (found.some((s) => s.cover === null)) lookForCovers().then(setSongs, () => undefined);
    }, fail);
  }, [fail]);

  const { tasks, look } = useWork(useCallback(() => void listSongs().then(setSongs, () => undefined), []));

  // Coming back to this page shows what was added or corrected meanwhile on another device, or on another computer that shares the folder.
  useEffect(() => {
    const again = () => { if (document.visibilityState === "visible") void listSongs().then(setSongs, () => undefined); };
    document.addEventListener("visibilitychange", again);
    return () => document.removeEventListener("visibilitychange", again);
  }, []);

  // How it went with the songs whose chords were being detected again. Each one keeps how many versions it had, because a new one means that it went well.
  const again = useRef(new Map<string, number>());
  useEffect(() => {
    for (const { id, listening, problem, ...song } of songs ?? []) {
      const had = again.current.get(id);
      const earlier = song.earlier - song.reworded;
      if (listening) again.current.set(id, had ?? earlier);
      else if (had !== undefined) {
        again.current.delete(id);
        if (earlier > had) setFresh((all) => [...all, id]);
        else if (problem) setError(problem);
      }
    }
  }, [songs]);

  const shown = useMemo(() => ordered((songs ?? []).filter((s) => matches(s, search)), order), [songs, search, order]);

  // Each song shows as soon as it is ready. A song added on its own opens after it is seen among the others, unless the person went to another meanwhile.
  const { now, added, total } = adding;
  useEffect(() => {
    if (!now) return;
    const soon = setTimeout(look, 400); // the program knows by then if it has to wait
    return () => clearTimeout(soon);
  }, [now, look]);
  const before = useRef(now);
  useLayoutEffect(() => {
    const finished = before.current && !now;
    before.current = now;
    if (!added.length) return;
    if (finished) look(); // so it is not both ready and in line
    if (finished && total === 1) setOpening(added[0].id);
    void refresh();
  }, [now, added, total, refresh, look]);
  useEffect(() => {
    if (!opening) return;
    const soon = setTimeout(() => { location.hash = opening; }, calm() ? 0 : GREETING);
    return () => {
      clearTimeout(soon);
      queue.clear();
    };
  }, [opening]);

  function add(files: File[]) {
    if (!files.length) return;
    setError("");
    const { fresh, known } = choose(files, [...songs ?? [], ...queue.pending()]);
    if (fresh.length) ask({ files: fresh, links: [], known });
    else if (known) queue.add([], known);
    else setError(tr("Ahí no hay ningún audio ni video."));
  }

  function ask(given: NonNullable<typeof asking>) {
    if (always) start(given, wants);
    else setAsking(given);
  }

  const start = ({ files, links, known }: NonNullable<typeof asking>, wants: Wants) => {
    if (files.length || links.length) queue.add([...files.map(fromFile(wants)), ...links.map(fromLink(wants))], known);
  };

  function answerWants(wants: Wants, always: boolean) {
    setAnswer({ wants, always });
    saveWants(wants, always);
    if (asking) start(asking, wants);
    setAsking(null);
  }

  function sortBy(next: Order) {
    setOrder(next);
    saveChoice("order", next);
  }

  function see(next: View) {
    setView(next);
    saveChoice("view", next);
  }

  function hearAgain(id: string, { parts, language }: Again) {
    setAsked(null);
    setError("");
    if (parts.includes("chords")) setSongs((all) => all && all.map((s) => (s.id === id ? { ...s, listening: true } : s)));
    void Promise.all([
      parts.includes("chords") && redetect(id).catch(fail),
      // The lyrics lean on the notes of the voice, so they are asked for once those are in line.
      (async () => {
        if (parts.includes("voice")) await askForMelody(id, true);
        if (parts.includes("lyrics")) await hearLyrics(id, language, true);
      })().catch(fail),
    ]).then(look).finally(() => void refresh());
  }

  function cancel({ file, task, lyrics, sending }: Item) {
    if (file) queue.remove(file);
    else if (task) dropTask(task).then(look, fail);
    else if (lyrics) stopLyrics(lyrics).then(look, fail);
    else {
      queue.cancel();
      // The program can have received it whole a moment ago, and then it does not notice that this page went away.
      setTimeout(() => getWork().then((tasks) => Promise.all(tasks.filter((one) => !one.song && one.asked === sending).map((one) => dropTask(one.id)))).then(look, fail), 500);
    }
  }

  const dropping = {
    onDragOver: (e: DragEvent) => { e.preventDefault(); setOver(true); },
    onDragLeave: (e: DragEvent) => { if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setOver(false); },
    onDrop: (e: DragEvent) => { e.preventDefault(); setOver(false); void dropped(e.dataTransfer).then(add); },
  };
  const drop = (
    <div className={`drop${over ? " over" : ""}`}>
      <button className="primary" onClick={() => input.current?.click()}>{tr("Elegir archivos")}</button>
      <p className="other">
        {"webkitdirectory" in HTMLInputElement.prototype && <button onClick={() => folder.current?.click()}>{tr("Carpeta")}</button>}
        <button onClick={() => setLinking(true)}>{tr("Enlace")}</button>
      </p>
      <p className="or">{tr("o suéltalos aquí")}</p>
      <input ref={input} type="file" accept="audio/*,video/*,.mkv,.flac,.opus" multiple hidden
        onChange={(e) => { add([...e.target.files ?? []]); e.target.value = ""; }} />
      <input ref={folder} type="file" webkitdirectory="" hidden
        onChange={(e) => { add([...e.target.files ?? []]); e.target.value = ""; }} />
    </div>
  );
  // On the iPad itself there is nothing to connect.
  const network = addresses.length > 0 && !addresses.some((address) => address.includes(`//${location.hostname}:`)) && (
    <p className="network">{tr("En el iPad, con el mismo wifi, abre")} <b>{addresses[0]}</b></p>
  );
  // Only on the computer itself, which is where that folder can be opened and a new version installed.
  const here = ["127.0.0.1", "localhost"].includes(location.hostname);
  const kept = place && here && (
    <p className="network">{tr("Tus canciones están en {folder}. Puedes cambiarlo en la ventana de Lunody.", { folder: place.folder })}</p>
  );
  const items = queued(adding, tasks, songs ?? []);
  const problem = (
    <>
      {here && <NewVersion />}
      {(error || notice) && <Failed text={error || notice} report={setReport} />}
      {!opening && <Added result={adding} close={queue.clear} report={setReport} />}
      <WorkList items={items} cancel={cancel} cancelFiles={queue.stop} />
    </>
  );
  const corner = <div className="corner"><button onClick={() => setListing(true)}>{tr("Modelos")}</button><Language /><Appearance /></div>;
  const models = listing && <Models close={() => { setListing(false); history.replaceState(null, "", location.pathname); }} />;
  const reporting = report !== null && <Report about={report} close={() => setReport(null)} />;
  const help = <p className="network"><button onClick={() => setReport(error || notice)}>{tr("Reportar un problema")}</button></p>;
  const links = linking && (
    <AddLinks start={adding.refused.flatMap((one) => one.link ?? [])} close={() => setLinking(false)}
      add={(found) => { setLinking(false); setError(""); ask({ files: [], links: found, known: 0 }); }} />
  );
  const question = asking && (
    <WhatToGet names={[...asking.files.map((f) => f.name.replace(/\.[^.]*$/, "")), ...asking.links]} wants={wants} always={always} onAnswer={answerWants} close={() => setAsking(null)} />
  );
  const taken: Text = wants.voice && wants.lyrics ? "Al añadir se sacan los acordes, la voz y la letra, sin preguntar."
    : wants.voice ? "Al añadir se sacan los acordes y la voz, sin preguntar."
      : wants.lyrics ? "Al añadir se sacan los acordes y la letra, sin preguntar." : "Al añadir se sacan los acordes, sin preguntar.";
  const answered = always && (
    <p className="network">{tr(taken)} <button onClick={() => setAsking({ files: [], links: [], known: 0 })}>{tr("Cambiar")}</button></p>
  );

  if (!songs?.length) {
    return (
      <main className="home" {...dropping}>
        <section className="open">
          {corner}
          <div className="welcome">
            <div className="pitch">
              <h1>{tr("Abre una canción y toca sus acordes")}</h1>
              <p>{tr("Del oído a las manos.")}</p>
            </div>
            {(songs || error) && <div className="hello"><Host busy={items.find((one) => !one.waits)} />{drop}</div>}
          </div>
          {network}
          {answered}
          {problem}
          {help}
        </section>
        {links}
        {question}
        {models}
        {reporting}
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
        <Brand />
        <input type="search" aria-label={tr("Buscar")} placeholder={tr("Buscar por título, artista o tonalidad")} value={search} onChange={(e) => setSearch(e.target.value)} />
        {corner}
      </header>
      <section className="library">
        <div className="heading">
          <h1>{tr("Tus canciones")}</h1>
          <p>{search.trim() ? tr("{n} de {total}", { n: shown.length, total: songs.length }) : songs.length}</p>
          <label>{tr("Ordenar por")}
            <select value={order} onChange={(e) => sortBy(e.target.value as Order)}>
              {Object.entries(ORDERS).map(([name, label]) => <option key={name} value={name}>{tr(label)}</option>)}
            </select>
          </label>
          <div className="views" role="group" aria-label={tr("Ver como")}>
            {(Object.keys(VIEWS) as View[]).map((one) => (
              <button key={one} aria-pressed={one === view} aria-label={tr(VIEWS[one])} title={tr(VIEWS[one])} onClick={() => see(one)}>
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d={ICONS[one]} /></svg>
              </button>
            ))}
          </div>
        </div>
        {problem}
        <ul className={view} ref={list}>
          {!search.trim() && <li className="card add">{drop}</li>}
          {view === "rows" && shown.length > 0 && (
            <li className="columns">
              <span aria-hidden="true">#</span>
              {COLUMNS.map((one) => <button key={one} aria-label={tr("Ordenar por {column}", { column: tr(ORDERS[one]).toLowerCase() })} aria-pressed={one === order} onClick={() => sortBy(one)}>{tr(ORDERS[one])}</button>)}
              <span aria-hidden="true">{tr("Listo")}</span>
            </li>
          )}
          {shown.map((s) => (
            <SongCard key={s.id} song={s} parts={partsOf(s, tasks)} fresh={fresh.includes(s.id)} hops={songs.length > 1 && arrived.includes(s.id)} ask={(action) => { setError(""); setAsked({ id: s.id, action }); }} fail={setError} />
          ))}
        </ul>
        {shown.length === 0 && <p className="none">{tr("Ninguna canción coincide con \"{search}\".", { search: search.trim() })} <button onClick={() => setSearch("")}>{tr("Ver todas")}</button></p>}
        {network}
        {kept}
        {answered}
        {help}
      </section>
      {links}
      {question}
      {models}
      {reporting}
      {answer && asked.action === "details" && <EditDetails {...answer} />}
      {answer && asked.action === "redetect" && <ChooseRedetect {...answer} parts={partsOf(chosen, tasks)} start={(again) => hearAgain(chosen.id, again)} />}
      {answer && asked.action === "earlier" && <EarlierVersions {...answer} />}
      {answer && asked.action === "delete" && <ConfirmDelete {...answer} shared={place?.shared ?? false} />}
    </main>
  );
}
