"use client";
import { useState } from "react";
import type { CardDetail } from "@/lib/api";

/** One card, plain face. Rarity is always written, never shown by colour alone. */
export default function UltimateCard({ card: c }: { card: CardDetail }) {
  const [broken, setBroken] = useState(false);
  const photo = broken ? null : c.photo;
  return (
    <article className="ucard" data-rarity={c.rarity} aria-label={`${c.display_name} card`}>
      <p className="ucard-rating"><b>{c.rating}</b> {c.position}</p>
      <h2>{c.display_name}</h2>
      <p className="ucard-rarity">{c.rarity}, {c.series}{c.season_year ? ` ${c.season_year}` : ""}{c.team_name ?? c.team ? `, ${c.team_name ?? c.team}` : ""}</p>
      {photo && (
        <figure className="photo">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={photo.url} alt="" referrerPolicy="no-referrer" onError={() => setBroken(true)} />
          <figcaption>Photo: {photo.author}, <a href={photo.page_url} target="_blank" rel="noreferrer">{photo.license}</a></figcaption>
        </figure>
      )}
      <dl className="facts">{c.attributes.map((a) => <div key={a.label}><dt>{a.label}</dt><dd>{a.value}</dd></div>)}</dl>
      {c.history && <p className="small">{c.history}</p>}
      {c.career_line.length > 0 && <p className="small">Career: {c.career_line.map((s) => `${s.label} ${s.value.toLocaleString()}`).join(", ")}</p>}
      <p className="small muted">{c.formula}, from {c.rating_source} data.</p>
    </article>
  );
}
