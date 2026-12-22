"use client";
import { useEffect, useRef, useState } from "react";
import Album from "@/components/album/Album";
import UltimateCard from "@/components/card/UltimateCard";
import { ErrorPanel } from "@/components/Game";
import { api, ApiError, type CardDetail, type Collection } from "@/lib/api";
import { refreshShop } from "@/lib/arcade";

const SEEN = "soccer-trivia-stuck"; // cards already stuck into the album; the others fly in

/** Cards not yet shown on this device; all of them count as seen from now on. */
function unseen(ids: string[]): Set<string> {
  try {
    const seen = new Set<string>(JSON.parse(localStorage.getItem(SEEN) ?? "[]"));
    localStorage.setItem(SEEN, JSON.stringify(ids));
    return new Set(ids.filter((id) => !seen.has(id)));
  } catch { return new Set(); } // private mode: nothing flies
}

export default function CollectionPage() {
  const [book, setBook] = useState<Collection | null>(null);
  const [fresh, setFresh] = useState(new Set<string>());
  const [open, setOpen] = useState<CardDetail | null>(null);
  const [cheer, setCheer] = useState(""); // pages finished on this visit
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const first = useRef<Set<string> | null>(null);
  const zoom = useRef<HTMLDialogElement>(null);
  const load = () => api.collection().then((b) => {
    setFresh(first.current ??= unseen(b.cards.map((c) => c.card_id)));
    if (b.rewards.pages.length) setCheer(b.rewards.pages.join("; "));
    setBook(b); setError(null);
  }, (e: ApiError) => setError(e));
  useEffect(() => { void load(); }, []);
  useEffect(() => { if (open && !zoom.current?.open) zoom.current?.showModal(); }, [open]);

  if (!book) return <><h1>Album</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <p className="muted">Loading</p>}</>;
  const owned = new Map(book.cards.map((c) => [c.card_id, c]));
  const view = (id: string) => { setNote(""); void api.card(id).then((d) => { setOpen(d); setError(null); }, (e: ApiError) => setError(e)); };
  const act = async (request: Promise<unknown>, said: string) => {
    setBusy(true); setNote("");
    try { await request; setNote(said); await load(); refreshShop().catch(() => {}); }
    catch (e) { setNote((e as ApiError).message); }
    setBusy(false);
  };
  const mine = open && owned.get(open.card_id);
  const top = book.costs.points.length;
  const points = mine ? book.costs.points[mine.level] : 0, coins = mine ? book.costs.coins[mine.level] : 0;
  const short = book.training < points || book.coins < coins;
  const spare = mine ? mine.quantity - 1 : 0;

  return (
    <>
      <h1>Album: {book.unique} of {book.pages.reduce((sum, p) => sum + p.slots.length, 0)} cards</h1>
      <p>Coins: <b>{book.coins}</b>. Training points: <b>{book.training}</b>. Rounds pay up to {book.cap} coins a day; {book.left} left today.</p>
      {book.cards.length === 0 && <p>No cards yet. <a href="/packs">Open your free Starter pack</a>.</p>}
      {cheer && <p className="status ok" role="status">Page complete: {cheer}. Your coins have been added.</p>}
      <ErrorPanel error={error} />
      <Album pages={book.pages} owned={owned} fresh={fresh} onOpen={view} />
      {open && (
        <dialog ref={zoom} className="zoom" aria-label={open.display_name} onClose={() => setOpen(null)}>
          <form method="dialog"><button type="submit" className="btn ghost">Close</button></form>
          <UltimateCard card={open} key={open.card_id} />
          {mine && (
            <section className="stack" aria-label="Upgrade this card">
              <p className="small">Level {mine.level} of {top}, shown rating {mine.shown}. Used {mine.used} {mine.used === 1 ? "time" : "times"} for a card bonus.</p>
              {mine.level < top && (
                <>
                  <button type="button" className="btn" disabled={busy || short} onClick={() => void act(api.upgradeCard(mine.card_id, mine.level + 1), `${mine.display_name} upgraded.`)}>
                    Upgrade to level {mine.level + 1}
                  </button>
                  <p className="small">Costs {points} training points and {coins} coins.{short && ` You have ${book.training} points and ${book.coins} coins.`}</p>
                </>
              )}
              {spare > 0 && (
                <button type="button" className="btn ghost" disabled={busy} onClick={() => void act(api.convertCard(mine.card_id), "Duplicates turned into training points.")}>
                  Turn {spare} {spare === 1 ? "duplicate" : "duplicates"} into {spare * (book.costs.per_duplicate[mine.rarity] ?? 0)} training points
                </button>
              )}
              <p role="status" className="status">{note}</p>
            </section>
          )}
        </dialog>
      )}
    </>
  );
}
