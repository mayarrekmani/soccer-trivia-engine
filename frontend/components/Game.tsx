"use client";
import { useEffect, useRef } from "react";
import type { Credit, Level, Stats } from "@/lib/api";
import Icon from "./Icon";

export function ErrorPanel({ error, onRetry }: { error: Error | null; onRetry?: () => void }) {
  if (!error) return null;
  return <div className="error" role="alert"><Icon name="warning" /><p>{error.message}</p>{onRetry && <button type="button" className="btn" onClick={onRetry}>Try again</button>}</div>;
}

/** `streak` is off for the grid, which does not keep one. */
export function Scorebar({ stats, streak = true }: { stats: Stats | null; streak?: boolean }) {
  const s = stats ?? { score: 0, streak: 0, correct: 0, attempts: 0 };
  return (
    <dl className="scorebug" aria-label="Scoreboard">
      <div><dt>Score</dt><dd>{s.score}</dd></div>
      {streak && <div><dt>Streak</dt><dd>{s.streak}</dd></div>}
      <div><dt>Correct</dt><dd>{s.correct}/{s.attempts}</dd></div>
    </dl>
  );
}

export function Setup({ intro, level, onLevel, onStart, busy, legend = "Difficulty", start = "Start round", children }: {
  intro: string; level: Level; onLevel: (l: Level) => void; onStart: () => void; busy: boolean; legend?: string; start?: string; children?: React.ReactNode;
}) {
  return (
    <form className="card" onSubmit={(e) => { e.preventDefault(); onStart(); }}>
      <p>{intro}</p>
      {children}
      <fieldset>
        <legend>{legend}</legend>
        <div className="radios">
          {(["easy", "medium", "hard"] as const).map((d) => (
            <label key={d}><input type="radio" name="level" checked={level === d} onChange={() => onLevel(d)} />{d[0].toUpperCase() + d.slice(1)}</label>
          ))}
        </div>
      </fieldset>
      <div><button type="submit" className="btn" disabled={busy}>{busy ? "Starting" : start}</button></div>
    </form>
  );
}

/** Takes focus when it appears, so keyboard and screen reader users keep their place. */
export function FocusHeading({ children }: { children: React.ReactNode }) {
  const h = useRef<HTMLHeadingElement>(null);
  useEffect(() => { h.current?.focus({ preventScroll: true }); }, []);
  return <h2 ref={h} tabIndex={-1}>{children}</h2>;
}

export function CreditLine({ credit, page }: { credit: Credit; page?: string | null }) {
  return (
    <figcaption>
      Photo: {credit.author}, {credit.license}
      {page && <>. <a href={page} target="_blank" rel="noreferrer">View on Wikimedia Commons</a></>}
    </figcaption>
  );
}

/** A linked photo, shown as it is. Plain img on purpose: never stored or optimised. */
export function Photo({ src, alt, credit, page }: { src: string; alt: string; credit: Credit; page?: string | null }) {
  return (
    <figure className="photo">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={src} alt={alt} referrerPolicy="no-referrer" />
      <CreditLine credit={credit} page={page} />
    </figure>
  );
}
