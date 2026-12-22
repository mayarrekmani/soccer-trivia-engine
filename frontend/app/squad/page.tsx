"use client";
import { useEffect, useState } from "react";
import Sticker from "@/components/card/Sticker";
import { ErrorPanel } from "@/components/Game";
import { api, ApiError, type Collection, type Squad } from "@/lib/api";
import { ROWS, squadImage } from "@/lib/squadImage";

export default function SquadPage() {
  const [squad, setSquad] = useState<Squad | null>(null);
  const [book, setBook] = useState<Collection | null>(null);
  const [pick, setPick] = useState<Record<string, string>>({});
  const [note, setNote] = useState("");
  const [error, setError] = useState<ApiError | null>(null);
  const fill = (s: Squad) => { setSquad(s); setPick(Object.fromEntries(s.slots.map((x) => [x.slot, x.card?.card_id ?? ""]))); };
  const load = () => {
    // one after the other: a brand-new player's record is created by the first call
    void api.collection().then(async (b) => { setBook(b); fill(await api.squad()); setError(null); }).catch((e: ApiError) => setError(e));
  };
  useEffect(load, []);

  if (!squad || !book) return <><h1>Squad</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <p className="muted">Loading</p>}</>;

  const owned = new Map(book.cards.map((c) => [c.card_id, c]));
  const taken = new Set(Object.values(pick).map((id) => owned.get(id)?.player_id));
  const changed = squad.slots.some((s) => pick[s.slot] !== (s.card?.card_id ?? ""));
  // live while cards are swapped; the saved number is the server's own
  const overall = changed ? Math.round(10 * squad.slots.reduce((sum, s) => sum + (owned.get(pick[s.slot])?.shown ?? 0), 0) / squad.slots.length) / 10 : squad.overall;
  const save = () => api.saveSquad(Object.fromEntries(Object.entries(pick).map(([k, v]) => [k, v || null])))
    .then((s) => { fill(s); setNote("Squad saved."); }, (e: ApiError) => setNote(e.message));
  const share = async () => {
    const blob = await squadImage(squad);
    if (!blob) return setNote("This browser cannot draw the image.");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "my-squad.png"; a.click();
    URL.revokeObjectURL(a.href);
  };

  return (
    <>
      <h1>Squad: {overall} overall</h1>
      <p>Pick eight cards you own. The overall is their average rating; an empty slot counts as 0.</p>
      {book.cards.length === 0 && <p>No cards yet. <a href="/packs">Open your free Starter pack</a>.</p>}
      <div className="squad-pitch">
        {ROWS.map((row) => (
          <ul key={row.join()} className="squad-row">
            {row.map((id) => {
              const slot = squad.slots.find((s) => s.slot === id)!;
              const card = owned.get(pick[id]);
              return (
                <li key={id}>
                  {card ? <Sticker card={card} rating={card.shown} /> : <span className="sticker-face vacant">{id}</span>}
                  <label>{id} <span className="sr-only">({slot.accepts.join(", ")})</span>
                    <select value={pick[id]} onChange={(e) => { setPick({ ...pick, [id]: e.target.value }); setNote(""); }}>
                      <option value="">Empty</option>
                      {book.cards.filter((c) => slot.accepts.includes(c.position) && (c.card_id === pick[id] || !taken.has(c.player_id)))
                        .map((c) => <option key={c.card_id} value={c.card_id}>{c.shown} {c.display_name} ({c.position}, {c.series})</option>)}
                    </select>
                  </label>
                </li>
              );
            })}
          </ul>
        ))}
      </div>
      <p className="row">
        <button type="button" className="btn" onClick={() => void save()}>Save squad</button>
        <button type="button" className="btn ghost" disabled={changed} onClick={() => void share()}>Download squad image</button>
        {changed && <span className="small">Save first to download the new lineup.</span>}
      </p>
      <p role="status" className="status">{note}</p>
    </>
  );
}
