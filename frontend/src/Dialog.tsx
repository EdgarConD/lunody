import { useEffect, useRef, type ReactNode } from "react";

/** A question over the page. Escape and a touch outside close it. The button marked with `data-safe` gets the focus, so Enter never loses anything. */
export function Dialog({ title, close, children }: { title: string; close: () => void; children: ReactNode }) {
  const box = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    box.current?.showModal();
    (box.current?.querySelector<HTMLElement>("[data-safe]") ?? box.current)?.focus();
  }, []);
  return (
    <dialog ref={box} tabIndex={-1} aria-label={title} onClose={close} onPointerDown={(e) => { if (e.target === box.current) box.current.close(); }}>
      <div>
        <h2>{title}</h2>
        {children}
      </div>
    </dialog>
  );
}
