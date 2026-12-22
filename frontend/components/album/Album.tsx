"use client";
import { useRef, useState } from "react";
import Sticker from "@/components/card/Sticker";
import type { AlbumPage, AlbumSlot, OwnedCard } from "@/lib/api";
import { BUST } from "@/lib/cardArt";

type Props = { pages: AlbumPage[]; owned: Map<string, OwnedCard>; fresh: Set<string>; onOpen: (id: string) => void };

/** The sticker book: numbered slots, turned by button, arrow key or swipe. */
export default function Album({ pages, owned, fresh, onOpen }: Props) {
  // open at the first page with something new to stick in
  const [at, setAt] = useState(() => Math.max(0, pages.findIndex((p) => p.slots.some((s) => fresh.has(s.card_id)))));
  const [back, setBack] = useState(false);
  const [missing, setMissing] = useState(false);
  const down = useRef<number | null>(null);
  const book = useRef<HTMLElement>(null);
  const sheet = useRef<HTMLDivElement>(null);
  const page = pages[at];
  if (!page) return <p>The album has no pages yet.</p>;
  const go = (i: number) => {
    if (i < 0 || i >= pages.length || i === at) return;
    // the page is remounted, so focus inside it would be lost and the arrow keys would stop
    if (sheet.current?.contains(document.activeElement)) book.current?.focus();
    setBack(i < at);
    setAt(i);
  };
  const have = (p: AlbumPage) => p.slots.filter((s) => owned.has(s.card_id)).length;
  const n = have(page), done = n === page.slots.length;

  const slot = (s: AlbumSlot, i: number) => {
    const card = owned.get(s.card_id);
    return (
      <li key={s.card_id} className={`sticker-slot${card ? "" : " missing"}${fresh.has(s.card_id) ? " fresh" : ""}`} style={{ "--i": i % 12 } as React.CSSProperties}>
        <span className="slot-no">{s.no}</span>
        {card ? (
          <button type="button" className="slot-open" onClick={() => onOpen(card.card_id)}>
            <span className="sr-only">Slot {s.no}, owned{fresh.has(s.card_id) && ", new"}: </span>
            <Sticker card={card} rating={card.shown} />
            {card.quantity > 1 && <span className="slot-dup">x{card.quantity}</span>}
          </button>
        ) : (
          <div className="slot-empty">
            <svg viewBox="0 0 100 110" aria-hidden="true"><path d={BUST} /></svg>
            <span className="sticker-name">{s.display_name}</span>
            <span className="sticker-meta">{s.position}, missing</span>
          </div>
        )}
      </li>
    );
  };

  const toggle = <label className="check"><input type="checkbox" checked={missing} onChange={(e) => setMissing(e.target.checked)} /> Show only missing</label>;
  if (missing) {
    const gaps = pages.flatMap((p) => p.slots).filter((s) => !owned.has(s.card_id));
    return (
      <section className="stack" aria-label="Album">
        {toggle}
        <p role="status">{gaps.length} missing</p>
        <ul className="sticker-slots">{gaps.map(slot)}</ul>
      </section>
    );
  }
  return (
    <section className="stack" aria-label="Album" ref={book} tabIndex={-1}
      onKeyDown={(e) => { if ((e.target as Element).tagName === "SELECT") return; if (e.key === "ArrowRight") go(at + 1); if (e.key === "ArrowLeft") go(at - 1); }}>
      {toggle}
      <label className="field">Go to page
        <select value={at} onChange={(e) => go(Number(e.target.value))}>
          {pages.map((p, i) => <option key={p.key} value={i}>{p.title} ({have(p)} of {p.slots.length})</option>)}
        </select>
      </label>
      <p className="sr-only" role="status">{page.title}: {n} of {page.slots.length} stuck in.</p>
      <div key={page.key} ref={sheet} className={`album-page${back ? " back" : ""}${done ? " done" : ""}`}
        onPointerDown={(e) => { down.current = e.clientX; }}
        onPointerUp={(e) => { const moved = down.current === null ? 0 : e.clientX - down.current; down.current = null; if (Math.abs(moved) > 60) go(at + (moved < 0 ? 1 : -1)); }}>
        <h2>{page.title}</h2>
        <p>{n} of {page.slots.length} stuck in. {done ? "Page complete." : `Fill the page for ${page.reward} coins.`}</p>
        <progress max={page.slots.length} value={n} aria-label={`${page.title} progress`} />
        <ul className="sticker-slots">{page.slots.map(slot)}</ul>
      </div>
      <div className="album-nav">
        <button type="button" className="btn ghost" onClick={() => go(at - 1)} aria-disabled={at === 0}>Previous page</button>
        <span className="small">Page {at + 1} of {pages.length}</span>
        <button type="button" className="btn ghost" onClick={() => go(at + 1)} aria-disabled={at === pages.length - 1}>Next page</button>
      </div>
    </section>
  );
}
