/** The mascot, a footballer drawn in layers from the part numbers the server stored. Original art, no badges or kits of real clubs. */
export type Look = Record<string, number | string>;

export const COLORS = ["#C8102E", "#1D4ED8", "#15803D", "#FFC21A", "#6D28D9", "#EA580C", "#0F766E", "#111827", "#E5E7EB", "#DB2777"];
const COLOR_NAMES = ["Red", "Blue", "Green", "Gold", "Purple", "Orange", "Teal", "Black", "Silver", "Pink"];
// the keys and list lengths are the server's part table
export const PARTS: [key: string, title: string, names: string[]][] = [
  ["shape", "Hairstyle", ["Short", "Curly", "Long"]],
  ["helmet", "Hair color", COLOR_NAMES],
  ["mask", "Shirt style", ["Plain", "Stripes", "Hoops", "Sash"]],
  ["jersey", "Shirt color", COLOR_NAMES],
  ["eyeblack", "Face paint", ["None", "Bars", "Stripes", "Arrows"]],
  ["accessory", "Accessory", ["None", "Glasses", "Headband", "Scarf", "Star", "Mustache", "Headphones", "Crown"]],
];

const HAIR = [
  "M29 46C27 22 40 16 51 16s25 6 23 30c-4-10-8-14-10-15-8 5-22 6-30 4-2 2-4 6-5 11z",
  "M27 50a9 9 0 011-15 10 10 0 019-14 12 12 0 0118-5 11 11 0 0115 10 9 9 0 017 14 8 8 0 01-3 10c0-10-5-17-8-18-8 4-22 5-30 2-4 3-6 9-9 16z",
  "M28 74C20 58 24 16 51 16s32 40 22 58l-6-4c6-12 6-30-3-38-8 5-22 6-28 4-4 8-5 22-1 34z",
];
const SHIRT = "M12 100c2-16 12-22 24-23l14 6 14-6c12 1 22 7 24 23z";
const PATTERNS = ["", "M28 79v21M40 80v20M60 80v20M72 79v21", "M19 87h62M14 95h72", "M28 79l34 21"];
const PAINT = ["", "M36 58h9M57 58h9", "M36 57h9M36 61h9M57 57h9M57 61h9", "M36 57l9 3-9 2zM66 57l-9 3 9 2z"];

export default function Avatar({ look, size = 96, label }: { look?: Look | null; size?: number; label?: string }) {
  const at = (k: string) => Number(look?.[k] ?? 0);
  // jersey -1: the favorite club's color when the server sent one, red otherwise
  const shirt = COLORS[at("jersey")] ?? (String(look?.team_color ?? "") || COLORS[0]);
  const extra = at("accessory");
  const ink = { fill: "#fff", stroke: "#111827", strokeWidth: 3, paintOrder: "stroke" };
  return (
    <svg className="avatar" viewBox="0 0 100 100" width={size} height={size} role={label ? "img" : undefined} aria-label={label} aria-hidden={label ? undefined : true}>
      <path d={SHIRT} fill={shirt} />
      <path d={PATTERNS[at("mask")]} stroke="#F2F4EF" strokeWidth="5" opacity=".75" />
      <path d={SHIRT} fill="none" stroke="#111827" strokeWidth="2" />
      <text x="50" y="98" textAnchor="middle" fontSize="15" fontWeight="800" {...ink}>{look?.number ?? 0}</text>
      <ellipse cx="51" cy="53" rx="22" ry="25" fill="#B5763F" />
      <circle cx="43" cy="49" r="3" fill="#111827" /><circle cx="60" cy="49" r="3" fill="#111827" />
      <path d="M45 66q6 4 12 0" fill="none" stroke="#111827" strokeWidth="2" strokeLinecap="round" />
      <path d={PAINT[at("eyeblack")]} stroke="#F2F4EF" strokeWidth={at("eyeblack") === 3 ? 1 : 2} fill="#F2F4EF" />
      <path d={HAIR[at("shape")]} fill={COLORS[at("helmet")]} stroke="#111827" strokeWidth="2" />
      {extra === 1 && <path d="M36 49a7 6 0 1014 0 7 6 0 10-14 0M53 49a7 6 0 1014 0 7 6 0 10-14 0M50 48h3" fill="none" stroke="#111827" strokeWidth="2" />}
      {extra === 2 && <path d="M29 35q22-8 45 0v6q-22-8-45 0z" fill="#F2F4EF" stroke="#111827" />}
      {extra === 3 && <path d="M34 74q17 10 34 0v9q-17 10-34 0zM40 80h9v18h-9z" fill="#F2F4EF" stroke="#111827" />}
      {extra === 4 && <path d="M70 12l3 6 7 1-5 5 1 7-6-4-6 4 1-7-5-5 7-1z" fill="#FFF7D6" stroke="#111827" />}
      {extra === 5 && <path d="M41 61q10-6 20 0q-10 5-20 0z" fill="#111827" />}
      {extra === 6 && <path d="M28 52C24 8 78 8 74 52M26 46h6v14h-6zM70 46h6v14h-6z" fill="none" stroke="#9CA3AF" strokeWidth="4" strokeLinecap="round" />}
      {extra === 7 && <path d="M35 18l2-13 9 8 6-9 5 9 9-8 1 13z" fill="#FFC21A" stroke="#111827" />}
    </svg>
  );
}
