"use client";
import { useEffect, useState } from "react";
import type { CardDetail } from "@/lib/api";
import { BUST, clubVars, pips } from "@/lib/cardArt";

/** One collectible card, front and back. Click, F or the button turns it over. */
export default function UltimateCard({ card: c }: { card: CardDetail }) {
  const [flipped, setFlipped] = useState(false);
  const [broken, setBroken] = useState(false); // a dead image link falls back to the drawing
  const photo = broken ? null : c.photo;
  const series = `${c.series}${c.season_year ? ` ${c.season_year}` : ""}`;

  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() !== "f" || e.ctrlKey || e.metaKey || e.altKey || (e.target as Element).closest?.("input, select, textarea")) return;
      setFlipped((f) => !f);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);

  return (
    <article className="ucard" aria-label={`${c.display_name} card`} style={clubVars(c.colors)}>
      {/* the button below does the same for keyboard and screen reader users */}
      <div className={`ucard-turn${flipped ? " flipped" : ""}`} onClick={(e) => { if (!(e.target as Element).closest("a")) setFlipped(!flipped); }}>
        <div className={`ucard-side ucard-front${c.rarity === "Elite" || c.rarity === "Iconic" ? " foil" : ""}`} inert={flipped}>
          <div className="ucard-window">
            {photo
              // eslint-disable-next-line @next/next/no-img-element
              ? <img src={photo.url} alt="" referrerPolicy="no-referrer" onError={() => setBroken(true)} />
              : <svg viewBox="0 0 100 110" preserveAspectRatio="xMidYMax meet" aria-hidden="true"><path d={BUST} /></svg>}
            <p className="ucard-rating"><b>{c.rating}</b> <span>{c.position}</span></p>
            <p className="ucard-series">{series}</p>
          </div>
          <div className="ucard-banner">
            <h2 className={c.display_name.length > 16 ? "long" : undefined}>{c.display_name}</h2>
            {c.team && <p>{c.team}</p>}
            <p className="ucard-rarity"><span aria-hidden="true">{pips(c.rarity)}</span> {c.rarity}</p>
          </div>
          <p className="ucard-credit">{photo
            ? <>Photo: {photo.author}, <a href={photo.page_url} target="_blank" rel="noreferrer">{photo.license}</a></>
            : "No photo: original drawing"}</p>
        </div>
        <div className="ucard-side ucard-back" inert={!flipped}>
          <h2>{c.display_name}</h2>
          <div className="ucard-scroll" role="region" aria-label={`${c.display_name} statistics`} tabIndex={0}>
            <ul className="ucard-attrs">{c.attributes.map((a) => (
              <li key={a.label}><span>{a.label}</span> <b>{a.value}</b><i aria-hidden="true" style={{ width: `${Math.min(100, a.value)}%` }} /></li>
            ))}</ul>
            <p>{c.history}</p>
            {c.career_line.length > 0 && <p><b>Career:</b> {c.career_line.map((s) => `${s.label} ${s.value.toLocaleString()}`).join(", ")}</p>}
            {c.table.length > 0 && (
              <table className="data">
                <caption>By season</caption>
                <thead><tr><th scope="col">Season</th>{c.columns.map((k) => <th key={k.key} scope="col" className="n">{k.label}</th>)}</tr></thead>
                <tbody>{c.table.map((r) => <tr key={r.season}><th scope="row">{r.season}</th>{c.columns.map((k) => <td key={k.key} className="n">{Number(r[k.key]).toLocaleString()}</td>)}</tr>)}</tbody>
              </table>
            )}
            <p className="muted">{c.formula}, from {c.rating_source} data.</p>
          </div>
        </div>
      </div>
      <button type="button" className="btn ghost" aria-pressed={flipped} onClick={() => setFlipped(!flipped)}>Turn card over (F)</button>
    </article>
  );
}
