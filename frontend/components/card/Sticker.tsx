import type { CardSummary } from "@/lib/api";
import { BUST, clubVars } from "@/lib/cardArt";

/** The small face of a card, for the album and the squad. */
export default function Sticker({ card: c, rating }: { card: CardSummary; rating: number }) {
  return (
    <span className="sticker-face" data-rarity={c.rarity} style={clubVars(c.colors)}>
      <svg viewBox="0 0 100 110" aria-hidden="true"><path d={BUST} /></svg>
      <b className="sticker-rating">{rating}</b>
      <span className="sticker-name">{c.display_name}</span>
      <span className="sticker-meta">{c.position}, {c.rarity}</span>
    </span>
  );
}
