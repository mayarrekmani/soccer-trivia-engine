"use client";
import { useEffect, useRef, useState } from "react";
import UltimateCard from "@/components/card/UltimateCard";
import { ErrorPanel } from "@/components/Game";
import { api, ApiError, type CardDetail, type CardSummary } from "@/lib/api";

export default function Ultimate() {
  const [list, setList] = useState<CardSummary[] | null>(null);
  const [open, setOpen] = useState<CardDetail | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [pos, setPos] = useState("");
  const [name, setName] = useState("");
  const zoom = useRef<HTMLDialogElement>(null);
  const load = () => api.cards().then((l) => { setList(l); setError(null); }, (e: ApiError) => setError(e));
  useEffect(() => { void load(); }, []);
  useEffect(() => { if (open && !zoom.current?.open) zoom.current?.showModal(); }, [open]);

  if (!list) return <><h1>Ultimate Team</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <p className="muted">Loading</p>}</>;
  const positions = [...new Set(list.map((c) => c.position))].sort();
  const shown = list.filter((c) => (!pos || c.position === pos) && c.display_name.toLowerCase().includes(name.toLowerCase()));
  return (
    <>
      <h1>Ultimate Team: {list.length} cards</h1>
      <p>Every card is rated by one published formula from real stats. Cards only come from <a href="/packs">packs</a>.</p>
      <ErrorPanel error={error} />
      <div className="row">
        <label className="field">Name <input type="text" value={name} onChange={(e) => setName(e.target.value)} /></label>
        <label className="field">Position <select value={pos} onChange={(e) => setPos(e.target.value)}>
          <option value="">All</option>{positions.map((p) => <option key={p}>{p}</option>)}
        </select></label>
      </div>
      <p className="small muted" role="status">{shown.length} shown</p>
      <ul className="utiles">
        {shown.map((c) => (
          <li key={c.card_id}>
            <button type="button" className="utile" data-rarity={c.rarity} onClick={() => api.card(c.card_id).then((d) => { setOpen(d); setError(null); }, (e: ApiError) => setError(e))}>
              <b>{c.rating}</b> <span>{c.display_name}</span> <span className="small muted">{c.position}, {c.rarity}, {c.series}</span>
            </button>
          </li>
        ))}
      </ul>
      {open && (
        <dialog ref={zoom} className="zoom" aria-label={open.display_name} onClose={() => setOpen(null)}>
          <form method="dialog"><button type="submit" className="btn ghost">Close</button></form>
          <UltimateCard card={open} key={open.card_id} />
        </dialog>
      )}
    </>
  );
}
