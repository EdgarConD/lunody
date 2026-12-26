import { useEffect, useRef, useState, type ReactNode } from "react";

interface Props {
  /** What it is called. A drawing or a text can be seen in its place. */
  label: string; icon?: ReactNode; text?: ReactNode; className?: string; children: (close: () => void) => ReactNode;
}

/** A button that opens a small panel over the page, so what is seldom used takes no room. */
export function Menu({ label, icon, text, className = "", children }: Props) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const touch = (event: PointerEvent) => { if (!box.current?.contains(event.target as Node)) setOpen(false); };
    const press = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      event.stopPropagation(); // Escape also leaves the chord being corrected
      setOpen(false);
      button.current?.focus();
    };
    document.addEventListener("pointerdown", touch);
    document.addEventListener("keydown", press);
    return () => {
      document.removeEventListener("pointerdown", touch);
      document.removeEventListener("keydown", press);
    };
  }, [open]);

  return (
    <div className={`menu ${className}`} ref={box}>
      <button ref={button} type="button" className="opener" aria-expanded={open} aria-label={icon || text ? label : undefined} title={icon || text ? label : undefined} onClick={() => setOpen(!open)}>
        {icon ?? <>{text ?? label}<svg viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.5l5 5 5-5" /></svg></>}
      </button>
      {open && <div className="panel" role="group" aria-label={label}>{children(() => setOpen(false))}</div>}
    </div>
  );
}
