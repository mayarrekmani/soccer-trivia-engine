"use client";
import { useEffect, useState } from "react";
import { ErrorPanel } from "@/components/Game";
import { api, ApiError, type Collection, type OwnedCard } from "@/lib/api";
import { refreshShop } from "@/lib/arcade";

/** The cards you hold: turn duplicates into training points and upgrade. The album comes later. */
export default function Cards() {
  const [book, setBook] = useState<Collection | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const load = () => api.collection().then((b) => { setBook(b); setError(null); }, (e: ApiError) => setError(e));
  useEffect(() => { void load(); }, []);

  if (!book) return <><h1>My cards</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <p className="muted">Loading</p>}</>;
  const act = async (request: Promise<unknown>, said: string) => {
    setBusy(true); setNote("");
    try { await request; setNote(said); setError(null); await load(); refreshShop().catch(() => {}); }
    catch (e) { setError(e as ApiError); }
    setBusy(false);
  };
  const top = book.costs.points.length;
  const row = (c: OwnedCard) => {
    const points = book.costs.points[c.level], coins = book.costs.coins[c.level], spare = c.quantity - 1;
    const short = book.training < points || book.coins < coins;
    return (
      <li key={c.card_id}>
        <details className="utile" data-rarity={c.rarity}>
          <summary><b>{c.shown}</b> <span>{c.display_name}</span> <span className="small muted">{c.position}, {c.rarity}{spare > 0 && `, x${c.quantity}`}</span></summary>
          <p className="small">Level {c.level} of {top}. Rated {c.rating} by the formula. Used {c.used} {c.used === 1 ? "time" : "times"} for a card bonus.</p>
          {c.level < top && (
            <>
              <button type="button" className="btn" disabled={busy || short} onClick={() => void act(api.upgradeCard(c.card_id, c.level + 1), `${c.display_name} upgraded.`)}>
                Upgrade to level {c.level + 1}
              </button>
              <p className="small">Costs {points} training points and {coins} coins.{short && ` You have ${book.training} points and ${book.coins} coins.`}</p>
            </>
          )}
          {spare > 0 && (
            <button type="button" className="btn ghost" disabled={busy} onClick={() => void act(api.convertCard(c.card_id), "Duplicates turned into training points.")}>
              Turn {spare} {spare === 1 ? "duplicate" : "duplicates"} into {spare * (book.costs.per_duplicate[c.rarity] ?? 0)} training points
            </button>
          )}
        </details>
      </li>
    );
  };
  return (
    <>
      <h1>My cards: {book.unique}</h1>
      <p>Coins: <b>{book.coins}</b>. Training points: <b>{book.training}</b>. Rounds pay up to {book.cap} coins a day; {book.left} left today.</p>
      <p className="small">Duplicate cards turn into training points. A card can be upgraded {top} times.</p>
      <ErrorPanel error={error} />
      <p role="status" className="status ok">{note}</p>
      {book.cards.length === 0 && <p>No cards yet. <a href="/packs">Open your free Starter pack</a>.</p>}
      <ul className="utiles">{[...book.cards].sort((a, b) => b.shown - a.shown).map(row)}</ul>
    </>
  );
}
