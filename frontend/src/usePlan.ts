import { useCallback, useEffect, useRef, useState } from "react";
import { getPlan } from "./api";
import type { Chart, Plan } from "./music";
import { tongue } from "./translate";

interface Asked { of: unknown[]; stop: AbortController; answer: Promise<Plan> }

/** What the plan depends on, with the language of its explanations. It is asked for again only when some of this changes. */
const basis = ({ chords, keys, bars, beatsPerBar, jazzKept, jazzPicks, jazzEdits, jazzLevel }: Chart) => [tongue(), chords, keys, bars, beatsPerBar, jazzKept, jazzPicks, jazzEdits, jazzLevel];
const equal = (a: unknown[], b: unknown[]) => a.every((one, i) => one === b[i]);

/**
 * The jazz version of a song, while it is `wanted`. The program works on the saved chart, so it is asked for once a correction is stored.
 * It is asked for once for each chart, however many times the person goes from one version to the other: the first time it has to listen to the voice, and
 * a request more for each touch would only make it wait longer.
 */
export function usePlan(songId: string, chart: Chart, wanted: boolean, saved: boolean) {
  const [found, setFound] = useState<{ of: unknown[]; plan: Plan } | null>(null);
  const [problem, setProblem] = useState("");
  const [tries, setTries] = useState(0);
  const asked = useRef<Asked | null>(null);
  const of = basis(chart);

  useEffect(() => {
    if (!wanted || !saved) return;
    if (!asked.current || !equal(asked.current.of, of)) {
      asked.current?.stop.abort();
      const stop = new AbortController();
      asked.current = { of, stop, answer: getPlan(songId, stop.signal) };
    }
    const mine = asked.current;
    let stale = false;
    mine.answer.then((plan) => {
      if (stale) return;
      setFound({ of, plan });
      setProblem("");
    }, (reason: Error) => {
      if (asked.current === mine) asked.current = null; // so that it can be asked for again
      if (!stale) setProblem(reason.message);
    });
    return () => { stale = true; };
  }, [songId, wanted, saved, tries, ...of]);
  useEffect(() => () => {
    asked.current?.stop.abort();
    asked.current = null;
  }, []);

  /** Going into the jazz version. What was found for another chart does not count, and after a failure it is asked for again. */
  const enter = useCallback(() => {
    setFound((before) => (before && equal(before.of, of) ? before : null));
    if (!problem) return;
    setProblem("");
    setTries((n) => n + 1);
  }, [problem, ...of]);

  return { found: found?.plan ?? null, problem, enter };
}
