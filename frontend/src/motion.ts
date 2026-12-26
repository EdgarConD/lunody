import { useLayoutEffect, useRef, type RefObject } from "react";
import { flushSync } from "react-dom";

/* What moves when something changes, and only for whoever does not ask their device for less motion. The movements that need no measures are in style.css.
   They only change what is seen: a click counts at once, and the music does not wait for any of them. */

export const calm = () => typeof matchMedia === "undefined" || matchMedia("(prefers-reduced-motion: reduce)").matches;

const EASE = "cubic-bezier(0.2, 0.8, 0.2, 1)";
/** Milliseconds a new song is shown among the others before it opens on its own. */
export const GREETING = 1100;

const play = (element: Element | null | undefined, from: Keyframe, delay = 0, duration = 320) =>
  element?.animate([from, {}], { duration, delay, easing: EASE, fill: "backwards" });

let travelling = false;

/** What fits in the window now. */
const inSight = (elements: Iterable<HTMLElement>) => [...elements].filter((one) => {
  const { top, bottom } = one.getBoundingClientRect();
  return bottom > 0 && top < innerHeight;
});

/** The cover of a song in the library, if it can be seen. */
const coverOf = (id: string): HTMLElement | undefined => inSight(document.querySelectorAll<HTMLElement>(`[data-song="${CSS.escape(id)}"] .frame`))[0];

/** A copy of a cover goes over the page from one place to another. Into a song it fades there, and out of it the picture comes up on the color of the header. */
function fly(picture: Node, from: DOMRect, to: DOMRect, opens: boolean) {
  document.querySelector(".flight")?.remove();
  const block = document.createElement("div");
  block.className = "flight";
  block.append(picture);
  block.querySelector("svg")?.setAttribute("preserveAspectRatio", "xMidYMid slice"); // it fills the block, as a photo does
  document.body.append(block);
  const at = ({ left, top, width, height }: DOMRect, radius: number): Keyframe => ({ left: `${left}px`, top: `${top}px`, width: `${width}px`, height: `${height}px`, borderRadius: `${radius}px` });
  const [small, large] = [6, 0];
  const move = block.animate([at(from, opens ? small : large), at(to, opens ? large : small)], { duration: 360, easing: "cubic-bezier(0.3, 0.8, 0.2, 1)", fill: "forwards" });
  if (opens) block.animate([{ opacity: 1, offset: 0.45 }, { opacity: 0 }], { duration: 360, fill: "forwards" });
  else (picture as Element).firstElementChild?.animate([{ opacity: 0 }, { opacity: 1, offset: 0.7 }, {}], { duration: 360 });
  move.finished.then(() => block.remove(), () => undefined);
}

/** From the library to a song, or back: the cover becomes the header of the song. `top` is how far down the new page starts. */
export function travel(id: string, opens: boolean, update: () => void, top: number) {
  const still = calm() || document.hidden;
  const header = () => document.querySelector(".stage");
  const old = still ? undefined : opens ? coverOf(id) : header();
  const from = old?.getBoundingClientRect();
  const picture = opens && old?.cloneNode(true);
  travelling = true;
  try { flushSync(update); } finally { travelling = false; }
  scrollTo(0, top);
  if (still) return;
  if (opens) {
    const stage = header();
    if (stage && from && picture) fly(picture, from, stage.getBoundingClientRect(), true);
    else play(stage, { transform: "translateY(-100%)" });
    return;
  }
  play(document.querySelector(".library"), { opacity: 0 }, 0, 260);
  const cover = coverOf(id);
  if (!from || !cover) return;
  fly(cover.cloneNode(true), from, cover.getBoundingClientRect(), false);
  cover.animate([{ visibility: "hidden" }, { visibility: "hidden" }], 360); // it is in the air
}

interface Spot { left: number; top: number; width: number }

/** Greets the song that is ready: its cover comes forward, its harmony is drawn from start to end and its marks light up. */
function greet(card: HTMLElement) {
  card.querySelector(".frame")?.animate([
    { transform: "scale(0.8)", opacity: 0, boxShadow: "0 0 0 0 var(--amber)" },
    { transform: "scale(1.05)", opacity: 1, boxShadow: "0 0 0 0.35rem var(--amber)", offset: 0.45 },
    { boxShadow: "0 0 0 1.1rem transparent" },
  ], { duration: 800, easing: "ease-out" });
  card.querySelector(".drawn")?.animate([{ clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0)" }], { duration: 700, delay: 150, easing: "ease-in-out", fill: "backwards" });
  card.querySelectorAll(".badge.ready").forEach((mark, i) => play(mark, { transform: "scale(0)" }, 400 + i * 120));
}

/**
 * The songs of the library go to their new places instead of jumping there, and the ones that are ready since the last look are greeted.
 * `ready` are all the songs that can be opened, also the ones a search leaves out, or null while they are not known.
 */
export function useShelf(list: RefObject<HTMLElement | null>, ready: string[] | null, view: string) {
  const last = useRef<{ spots: Map<string, Spot>; ready: Set<string>; view: string } | null>(null);
  useLayoutEffect(() => {
    if (!ready) return;
    const cards = [...list.current?.querySelectorAll<HTMLElement>("[data-song]") ?? []];
    const before = last.current;
    // Not where they are seen but where they belong, which does not change while they move.
    const spots = new Map(cards.map((card): [string, Spot] => [card.dataset.song!, { left: card.offsetLeft, top: card.offsetTop, width: card.offsetWidth }]));
    last.current = { spots, ready: new Set(ready), view };
    if (calm()) return;
    if (!before || before.view !== view) {
      if (!travelling) inSight(cards).forEach((card, i) => play(card, { opacity: 0, transform: "translateY(0.8rem)" }, Math.min(i, 14) * 30));
      return;
    }
    for (const card of cards) {
      const id = card.dataset.song!;
      const [was, is] = [before.spots.get(id), spots.get(id)!];
      if (!before.ready.has(id) && last.current.ready.has(id)) greet(card);
      else if (!was) play(card, { opacity: 0 });
      else if (was.width === is.width && (was.left !== is.left || was.top !== is.top)) play(card, { transform: `translate(${was.left - is.left}px, ${was.top - is.top}px)` });
    }
  });
}

/** Folds the menu away, and what is under it goes up with it. It comes back the same way, also from halfway. */
export function useFold(box: RefObject<HTMLElement | null>, away: boolean) {
  const last = useRef(away);
  const going = useRef<Animation | null>(null);
  useLayoutEffect(() => {
    if (last.current === away) return;
    last.current = away;
    const menu = box.current!;
    const halfway = going.current && menu.offsetHeight;
    going.current?.cancel();
    going.current = null;
    menu.classList.remove("folding");
    if (calm()) return;
    menu.classList.add("folding"); // so it is seen while it goes
    const full = menu.offsetHeight;
    const gap = menu.nextElementSibling ? parseFloat(getComputedStyle(menu.parentElement!).rowGap) || 0 : 0;
    const at = (height: number): Keyframe => ({ height: `${height}px`, marginBottom: `${gap * (height / full - 1)}px`, opacity: height / full });
    const move = menu.animate([at(halfway ?? (away ? full : 0)), at(away ? 0 : full)], { duration: 260, easing: "ease-in-out", fill: "forwards" });
    going.current = move;
    move.onfinish = () => {
      menu.classList.remove("folding");
      move.cancel();
      going.current = null;
    };
  }, [box, away]);
}

/** The panel to correct a chord comes up from the edge, only when it was not there: from one chord to another it stays. */
export function useRise(page: RefObject<HTMLElement | null>, open: boolean) {
  useLayoutEffect(() => {
    if (open && !calm()) play(page.current?.querySelector(".editor"), { transform: "translateY(100%)" }, 0, 260);
  }, [page, open]);
}

/** The beats where a chord is written that was not there, or was another one. */
export const rewritten = (before: Map<number, string>, now: Map<number, string>) => new Set([...now].filter(([beat, name]) => before.get(beat) !== name).map(([beat]) => beat));

const STEP = 28; // milliseconds from one bar to the next
const LONGEST = 380; // the last ones wait no more than this
/** How long a bar waits for its turn. The change starts where the music is, because that is what is read first. */
export const turnAt = (bar: number, start: number) => Math.min(LONGEST, Math.abs(bar - start) * STEP);

/** The bars come one after another when the sheet opens. After that, only the chords that change turn over, as when going from one version to the other. `names` says what is written at each beat. */
export function useTurns(sheet: RefObject<HTMLElement | null>, names: Map<number, string>, here: number) {
  const last = useRef<Map<number, string> | null>(null);
  useLayoutEffect(() => {
    const before = last.current;
    if (before === names) return;
    last.current = names;
    if (calm()) return;
    const all = [...sheet.current!.children] as HTMLElement[];
    const seen = inSight(all);
    if (!before) return seen.forEach((bar, i) => play(bar, { opacity: 0, transform: "translateY(0.9rem)" }, turnAt(i, 0)));
    const changed = rewritten(before, names);
    if (!changed.size) return;
    const start = all.indexOf(seen.includes(all[here]) ? all[here] : seen[0]);
    for (const bar of seen) {
      const delay = turnAt(all.indexOf(bar), start);
      const chords = [...bar.querySelectorAll<HTMLElement>(".beat")].filter((beat) => changed.has(Number(beat.dataset.beat)));
      for (const beat of chords) play(beat.querySelector(".chord"), { opacity: 0, transform: "perspective(20rem) rotateX(-90deg)" }, delay, 380);
      if (chords.length) bar.querySelectorAll(".drawing").forEach((drawing) => play(drawing, { opacity: 0 }, delay, 380));
    }
  }); // on every change, to look at where the music is only when the chords are others
}
