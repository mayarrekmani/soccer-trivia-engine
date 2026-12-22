import type { Squad } from "./api";
import { BUST, ink, pips } from "./cardArt";

/** Formation from the front line back; the page and the image both use it. */
export const ROWS = [["FWD1", "FWD2"], ["MID1", "MID2"], ["DEF1", "DEF2"], ["GK", "FLEX"]];

/** The squad drawn in code on our own pitch: no logos, badges, kits or photos. */
export async function squadImage(squad: Squad): Promise<Blob | null> {
  const W = 1080, H = 1350, cw = 330, ch = 250;
  const c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d");
  if (!g) return null;
  await document.fonts.ready;
  const family = getComputedStyle(document.documentElement).getPropertyValue("--font-display") || "sans-serif";
  const font = (size: number) => { g.font = `800 ${size}px ${family}`; };

  g.fillStyle = "#11402A"; g.fillRect(0, 0, W, H);
  g.fillStyle = "#0C2B1D";
  for (let y = 150; y < H - 90; y += 220) g.fillRect(0, y, W, 110); // mown stripes
  g.strokeStyle = "#7FA58D"; g.lineWidth = 4;
  g.strokeRect(40, 150, W - 80, H - 240);
  g.beginPath(); g.moveTo(40, 705); g.lineTo(W - 40, 705); g.stroke();
  g.beginPath(); g.arc(W / 2, 705, 120, 0, 2 * Math.PI); g.stroke();
  g.strokeRect(W / 2 - 220, H - 250, 440, 160);
  g.strokeRect(W / 2 - 220, 150, 440, 160);

  g.textAlign = "left"; g.fillStyle = "#F3F6F1"; font(76); g.fillText("My squad", 40, 108);
  g.textAlign = "right"; g.fillStyle = "#FFD02E"; g.fillText(`${squad.overall} overall`, W - 40, 108);

  ROWS.forEach((row, r) => row.forEach((id, i) => {
    const slot = squad.slots.find((s) => s.slot === id);
    const x = W / 2 + (i ? 60 : -60 - cw), y = 170 + r * (ch + 24);
    const card = slot?.card;
    const [c1, c2] = card?.colors ?? ["#1B3D2A", "#7FA58D"];
    g.fillStyle = c2; g.fillRect(x - 6, y - 6, cw + 12, ch + 12);
    g.fillStyle = c1; g.fillRect(x, y, cw, ch);
    g.save();
    g.translate(x + cw - 145, y + 12); g.scale(1.3, 1.3);
    g.fillStyle = ink(c1); g.globalAlpha = .28; g.fill(new Path2D(BUST));
    g.restore();
    g.fillStyle = ink(c1); g.textAlign = "left";
    if (!card) { font(48); g.fillText(`${id.replace(/\d$/, "")}: empty`, x + 20, y + ch - 30, cw - 40); return; }
    font(88); g.fillText(String(card.shown), x + 20, y + 92);
    font(30); g.fillText(card.position, x + 22, y + 130);
    font(44); g.fillText(card.display_name, x + 20, y + ch - 56, cw - 40);
    font(26); g.fillText(`${pips(card.rarity)} ${card.rarity}`, x + 20, y + ch - 20, cw - 40);
  }));

  g.textAlign = "center"; g.fillStyle = "#F3F6F1"; font(30);
  g.fillText("Soccer Trivia Engine. Unofficial fan project.", W / 2, H - 36);
  return new Promise((done) => c.toBlob(done, "image/png"));
}
