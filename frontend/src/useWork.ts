import { useCallback, useEffect, useRef, useState } from "react";
import { getWork, type Task } from "./api";

const EVERY = 2500; // milliseconds

/** What the program is doing, also when another device asked for it. `changed` runs when something starts or ends. */
export function useWork(changed: () => void): { tasks: Task[]; look: () => void } {
  const [tasks, setTasks] = useState<Task[]>([]);
  const before = useRef("");
  const look = useCallback(() => {
    getWork().then((found) => {
      setTasks(found);
      const now = found.map((task) => task.id).join();
      if (now !== before.current) changed();
      before.current = now;
    }, () => undefined); // what the person does next says that the program is closed
  }, [changed]);
  useEffect(() => {
    look();
    const timer = setInterval(() => { if (!document.hidden) look(); }, EVERY);
    return () => clearInterval(timer);
  }, [look]);
  return { tasks, look };
}
