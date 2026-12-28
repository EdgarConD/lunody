import { useLayoutEffect, useRef, useState, useSyncExternalStore, type RefObject } from "react";
import { hopFrom } from "./motion";

/* There is only one rabbit, so it is seen in one place at a time. Each place where it could be asks for it, and the one that matters most has it. */

/** How much each place matters. Between two that matter the same, the rabbit stays where it was. */
export const RANK = { header: 0, page: 1, host: 2, card: 3, entrance: 4 };

interface Spot { rank: number; drawing: RefObject<SVGSVGElement | null>; /** It is seen to go there from the place before, and from there to the next one. */ hops: boolean }

const spots: Spot[] = [];
const listeners = new Set<() => void>();
let holder: Spot | undefined;
let left: { box: DOMRect; at: number } | null = null;

function choose() {
  const best = spots.reduce<Spot | undefined>((most, one) => (!most || one.rank > most.rank ? one : most), undefined);
  const next = holder && best && spots.includes(holder) && holder.rank === best.rank ? holder : best;
  if (next === holder) return;
  // Still drawn at this moment, also when its page is about to go.
  const drawing = holder?.drawing.current;
  if (holder) left = holder.hops && drawing ? { box: drawing.getBoundingClientRect(), at: performance.now() } : null;
  holder = next;
  listeners.forEach((tell) => tell());
}

const subscribe = (tell: () => void) => {
  listeners.add(tell);
  return () => { listeners.delete(tell); };
};

/** Whether the rabbit is in this place now. */
export function useTurn(rank: number, drawing: RefObject<SVGSVGElement | null>, hops = false): boolean {
  const [spot] = useState<Spot>(() => ({ rank, drawing, hops }));
  useLayoutEffect(() => {
    spots.push(spot);
    choose();
    return () => {
      spots.splice(spots.indexOf(spot), 1);
      choose();
    };
  }, [spot]);
  const mine = useSyncExternalStore(subscribe, () => holder === spot);
  useLayoutEffect(() => {
    if (mine && hops && left && performance.now() - left.at < 200) hopFrom(left.box, drawing.current);
    if (mine) left = null;
  }, [mine, hops, drawing]);
  return mine;
}

/** Whether nobody has touched anything for a while. */
export function useIdle(after: number): boolean {
  const [idle, setIdle] = useState(false);
  const timer = useRef(0);
  useLayoutEffect(() => {
    const wake = () => {
      setIdle(false);
      clearTimeout(timer.current);
      timer.current = window.setTimeout(() => setIdle(true), after);
    };
    const signs = ["pointermove", "pointerdown", "keydown", "wheel", "touchstart", "dragover"];
    signs.forEach((one) => window.addEventListener(one, wake, { passive: true }));
    wake();
    return () => {
      clearTimeout(timer.current);
      signs.forEach((one) => window.removeEventListener(one, wake));
    };
  }, [after]);
  return idle;
}
