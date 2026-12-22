"use client";
import { useEffect, useRef, useState } from "react";
import { ErrorPanel } from "@/components/Game";
import { api, ApiError, type Opened, type Pack } from "@/lib/api";
import { refreshShop, useArcade } from "@/lib/arcade";
import { cue } from "@/lib/sound";
import { forgetOwned } from "@/lib/useOwned";

export default function Packs() {
  const { shop } = useArcade();
  const [opened, setOpened] = useState<Opened | null>(null);
  const [shown, setShown] = useState(0); // cards turned face up so far
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const key = useRef<Record<string, string>>({}); // one per pack, kept until the purchase answers, so a retry cannot pay twice
  const load = () => { void refreshShop().then(() => setError(null), (e: ApiError) => setError(e)); };
  useEffect(load, []);

  if (!shop) return <><h1>Packs</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <p className="muted">Loading</p>}</>;

  const open = async (request: () => Promise<Opened>, settled?: () => void) => {
    setBusy(true);
    try {
      const got = await request();
      settled?.();
      forgetOwned();
      setOpened(got);
      setShown(window.matchMedia("(prefers-reduced-motion: reduce)").matches ? got.cards.length : 0);
      setError(null);
      await refreshShop();
    } catch (e) {
      const status = (e as ApiError).status;
      if ([402, 404, 409, 422].includes(status)) settled?.(); // refused: nothing was charged
      setError(e as ApiError);
    }
    setBusy(false);
  };
  const buy = (p: Pack) => {
    const k = (key.current[p.pack] ??= crypto.randomUUID());
    return open(() => api.buyPack(p.pack, k), () => { delete key.current[p.pack]; });
  };
  const next = () => { cue("reveal"); setShown((n) => n + 1); };
  const left = opened ? opened.cards.length - shown : 0;

  return (
    <>
      <h1>Packs</h1>
      <p role="status">Coins: <b>{shop.coins}</b>. Rounds pay up to {shop.cap} coins a day; {shop.left} left today. Cards are never for sale for real money.</p>
      <ErrorPanel error={error} />
      {!!shop.waiting?.length && (
        <section aria-label="Free packs" className="stack">
          <h2>Waiting for you</h2>
          {shop.waiting.map((w) => (
            <p key={w.id} className="row">
              <button type="button" className="btn" disabled={busy} onClick={() => void open(() => api.openFree(w.id))}>Open your {w.title} pack</button>
              <span className="small">{w.size} cards, free</span>
            </p>
          ))}
        </section>
      )}
      {opened && (
        <section aria-label="Pack opened" className="stack">
          <h2>Your pack</h2>
          <ul className="utiles">
            {opened.cards.map((c, i) => i < shown
              ? <li key={i} className="utile pack-card" data-rarity={c.rarity} data-card={c.card_id} data-name={c.display_name}><b>{c.rating}</b> <span>{c.display_name}</span> <span className="small muted">{c.position}, {c.rarity}, {c.series}</span></li>
              : <li key={i} className="utile pack-card down">Face down</li>)}
          </ul>
          {left > 0
            ? <p className="row"><button type="button" className="btn" onClick={next}>Turn over next card</button> <button type="button" className="btn ghost" onClick={() => setShown(opened.cards.length)}>Skip</button></p>
            : <p>All cards are yours. <a href="/collection">Stick them in your album</a>.</p>}
        </section>
      )}
      <ul className="packs">
        {shop.packs.map((p) => (
          <li key={p.pack} className="card">
            <h2>{p.title}</h2>
            <p><b>{p.price} coins</b>, {p.size} cards. {p.guarantee}. {p.series}.</p>
            <div className="tablewrap" role="region" aria-label={`${p.title} pack odds`} tabIndex={0}>
              <table className="data">
                <caption className="small">Odds per card</caption>
                <thead><tr><th scope="col">Rarity</th><th scope="col" className="n">First card</th><th scope="col" className="n">Other cards</th></tr></thead>
                <tbody>{p.rarities.map((r, i) => <tr key={r}><th scope="row">{r}</th><td className="n">{p.first_card_odds[i]}%</td><td className="n">{p.odds[i]}%</td></tr>)}</tbody>
              </table>
            </div>
            <div><button type="button" className="btn" disabled={busy || shop.coins < p.price} onClick={() => void buy(p)}>
              {shop.coins < p.price ? `Need ${p.price - shop.coins} more coins` : `Buy for ${p.price} coins`}
            </button></div>
          </li>
        ))}
      </ul>
    </>
  );
}
