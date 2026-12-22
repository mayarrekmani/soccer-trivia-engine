/** Original art and color helpers shared by the card, the album and the squad image. */

/** Our own drawing: head and shoulders in a 100 by 110 box. */
export const BUST = "M50 14c13 0 21 10 21 25 0 17-9 31-21 31S29 56 29 39c0-15 8-25 21-25zM4 110c1-20 9-29 27-34l9-4c2 6 6 9 10 9s8-3 10-9l9 4c18 5 26 14 27 34z";

export const RARITIES = ["Common", "Uncommon", "Rare", "Elite", "Iconic"];
export const pips = (rarity: string) => "◆".repeat(RARITIES.indexOf(rarity) + 1) + "◇".repeat(4 - RARITIES.indexOf(rarity));

/** Black or white, whichever reads better on `hex`. */
export function ink(hex: string): string {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const v = parseInt(hex.slice(i, i + 2), 16) / 255;
    return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
  });
  return .2126 * r + .7152 * g + .0722 * b > .18 ? "#000000" : "#FFFFFF";
}

export const clubVars = ([c1, c2]: string[]) => ({ "--c1": c1, "--c2": c2, "--on-c1": ink(c1) }) as React.CSSProperties;
