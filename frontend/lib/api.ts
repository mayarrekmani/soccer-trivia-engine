import { signedIn } from "./account";

export type Meta = { imported_at: string; players: number; features: string[] };
export type Level = "easy" | "medium" | "hard";
export type Stats = { score: number; streak: number; correct: number; attempts: number };
export type Credit = { author: string; license: string };
export type Face = { name: string; headshot_url: string | null; author: string | null; license: string | null; page_url: string | null };
export type Clue = { kind: string; title: string; lines: string[]; image: string | null; credit: Credit | null };
export type Challenge = {
  challenge_id: string; session_id: string; prompt: string; rules_text: string; difficulty: Level; attempts_left: number | null;
  headshot_url: string | null; photo_credit: Credit | null; choices: string[] | null;
  clues: Clue[] | null; clue_total: number | null; players: Face[] | null; options: string[] | null;
};
export type PlayerDetail = {
  name: string; position: string; birth_date: string | null; nationality: string | null; caps: number | null;
  headshot_url: string | null; photo: (Credit & { page_url: string }) | null;
  teams: { season: number; team_id: string; team: string; games: number }[];
  career: Record<string, number>;
};
export type Reveal = { player: PlayerDetail | null; connection: string | null; examples: string[] | null };
export type Verdict = { result: string; message: string; points: number; stats: Stats; attempts_left: number | null; round_over: boolean; player: { name: string } | null; reveal: Reveal | null };
export type Hit = { player_id: string; name: string; position: string; first_season: number; last_season: number };
export type Answer = { answer?: string; player_id?: string; label: string };
export type Grid = { rules_text: string;
  challenge_id: string; session_id: string; rows: { label: string }[]; cols: { label: string }[]; cutoff: number;
  cells: { row: number; col: number; player_id: string | null; name: string | null; points: number; eligible: number | null; examples: string[] | null }[];
  guesses_left: number; over: boolean; stats: Stats; result?: string; message?: string;
};

export type Run = { session_id: string; challenge: Challenge | null; step: number; lives: number; score: number; correct: number; best_streak: number; multiplier: number };
export type DailyState = { date: string; seconds_to_next: number; rounds: { done: boolean; solved: boolean; gave_up: boolean }[]; stats: Stats | null; streak: number | null };
export type SlotName = "GK" | "DEF1" | "DEF2" | "MID1" | "MID2" | "FWD1" | "FWD2" | "FLEX";
export type Wedge = { tag: string; group: string; label: string; full: string };
export type Spin = {
  challenge_id: string; session_id: string; constraint: { label: string } | null; wheel: { wedges: Wedge[]; landed: number } | null;
  picks: Partial<Record<SlotName, { name: string }>>; respins: number; rules_text: string;
};
export type SpinPick = Spin & { ok: boolean; reason: string | null; value: number | null; share: number | null };
export type LineupRow = { slot: SlotName; name: string | null; value: number };
export type LineupResult = { percent: number; grade: string; points: number; lineup: LineupRow[]; optimal: LineupRow[] };

export type Look = Record<string, number | string>;
export type Quest = { title: string; value: number; goal: number; weekly: boolean; xp: number };
export type Progress = {
  xp: number; level: number; title: string; level_xp: number; level_need: number; streak: number; multiplier: number;
  best_streak: number; day_streak: number; freezes: number; rounds: number; correct: number;
  modes: Record<string, { rounds: number; correct: number; best_xp: number; best_streak: number }>; imported: boolean;
  avatar?: Look | null; next_unlock?: number | null; quests?: Quest[]; difficulty?: Level;
};
export type Reward = {
  xp: number; correct: number; level_up: boolean; progress: Progress; achievements?: string[]; quests?: string[];
  card_bonus?: { player: string; rarity: string; xp: number }[]; coins?: number; coins_left?: number | null; coins_total?: number | null; pack_price?: number | null;
};
export type CardSummary = {
  card_id: string; player_id: string; display_name: string; position: string; team: string | null;
  series: string; season_year: number | null; rating: number; rarity: string; colors: string[];
};
export type StatLine = { label: string; value: number };
export type CardDetail = CardSummary & {
  attributes: StatLine[]; career_line: StatLine[]; history: string; rating_source: string; formula: string;
  photo: (Credit & { url: string; page_url: string }) | null;
  columns: { label: string; key: string }[]; table: ({ season: string } & Record<string, number | string>)[];
};
export type AlbumSlot = { no: number; card_id: string; display_name: string; position: string };
export type AlbumPage = { key: string; title: string; series: string; reward: number; slots: AlbumSlot[] };
export type Squad = { overall: number; slots: { slot: string; accepts: string[]; card: (CardSummary & { shown: number }) | null }[] };
export type OwnedCard = CardSummary & { quantity: number; level: number; shown: number; used: number };
export type Collection = {
  cards: OwnedCard[]; unique: number; copies: number; training: number; coins: number; cap: number; left: number;
  costs: { points: number[]; coins: number[]; per_duplicate: Record<string, number> };
  pages: AlbumPage[]; rewards: { coins: number; packs: string[]; pages: string[] };
};
export type Pack = { pack: string; title: string; price: number; size: number; guarantee: string; series: string; rarities: string[]; odds: number[]; first_card_odds: number[] };
export type Shop = { coins: number; cap: number; left: number; waiting?: { id: string; title: string; size: number }[]; packs: Pack[] };
export type Opened = { coins: number; replay: boolean; cards: CardSummary[] };
export type Trophy = { group: string; title: string; text: string; earned: string | null; rarity: number | null };
export type AvatarState = { avatar: Look; level: number; locks: Record<string, (number | null)[]>; favorite_team: string | null };
export type Team = { team_id: string; name: string };
export type Lineup = { percent: number; grade: string; day: string; players: string[] };
export type Profile = { username: string; csrf: string; streak: number; standings: { mode: string; rank: number; score: number }[] };
export type BoardRow = { rank: number; username: string; score: number; avatar?: Look | null };
export type Board = { entries: BoardRow[]; you: BoardRow | null };
export type HistoryRound = {
  challenge_id: string; mode: string; difficulty: string; created_at: string; status: "open" | "finished"; points: number;
  answers: { submitted: string; result: string }[];
};
export type Session = { stats: Stats & { best_streak: number }; history: HistoryRound[] };

export const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

// What a player reads when the API refuses something; its developer strings never show.
const KNOWN: Record<string, string> = {
  "not enough coins": "You do not have enough coins for that yet. Nothing was charged.",
  "not enough training points": "You need more training points for that upgrade.",
  "this pack has no cards yet": "This pack has no cards yet. Nothing was charged.",
  "you do not own that card": "You do not own that card.",
  "this card is at its top level": "This card is already at its top level.",
  "this card changed; reload and try again": "This card changed. Reload the page and try again.",
};
function friendly(detail: unknown, status: number): string {
  if (typeof detail === "string" && KNOWN[detail]) return KNOWN[detail];
  if (detail === "No licensed player photos are loaded yet.") return "Photo rounds are not open yet because no licensed player photos are loaded. Try another mode.";
  if (detail === "no_valid_combination") return "No round fits this difficulty. Choose another one and start again.";
  if (detail === "round already over") return "That round is already over. Start the next one.";
  if (status === 429) return "Too many tries. Wait a minute, then try again.";
  if (status >= 500) return "The game server had a problem. Try again in a moment.";
  return "That did not work. Reload the page and try again.";
}

type Options = { signal?: AbortSignal; headers?: Record<string, string>; viaSite?: boolean };

async function request<T>(path: string, body?: object, { signal, headers, viaSite }: Options = {}): Promise<T> {
  // signed-in and account requests go through this website, where the sign-in cookie lives
  const me = signedIn();
  const own = viaSite || me !== null || path.startsWith("/account") || path.startsWith("/boards");
  const all: Record<string, string> = { ...(body ? { "Content-Type": "application/json" } : {}), ...headers };
  if (own) all["x-requested-with"] = "soccer-trivia";
  if (me) all["x-csrf-token"] = me.csrf;
  let r: Response;
  try {
    r = await fetch((own ? "/api" : BASE) + path, { method: body ? "POST" : "GET", headers: all, body: body && JSON.stringify(body), signal });
  } catch {
    throw new ApiError("Cannot reach the game server. It may be waking up; try again in a moment.", 0);
  }
  if (!r.ok) {
    const detail = await r.json().then((j) => j.detail, () => null);
    // account and profile refusals are written for the player; the rest are developer strings
    const plain = typeof detail === "string" && r.status < 500 && /^\/(account|avatar)/.test(path);
    throw new ApiError(plain ? detail[0].toUpperCase() + detail.slice(1) : friendly(detail, r.status), r.status);
  }
  return (r.status === 204 ? undefined : await r.json()) as T;
}

const PLAYER = "soccer-trivia-player";
let volatile: string | undefined;
/** This browser's anonymous progress record. Only the server writes to it. */
function playerId() {
  try {
    let id = localStorage.getItem(PLAYER);
    if (!id) localStorage.setItem(PLAYER, (id = crypto.randomUUID()));
    return id;
  } catch { return (volatile ??= crypto.randomUUID()); } // private mode: progress lasts until reload
}
const mine = <T>(path: string, body?: object) => request<T>(path, body, { headers: { "x-player": playerId() } });

/** The remembered difficulty, undefined when the server cannot say. */
let level: Promise<Level | undefined> | null = null;
if (typeof window !== "undefined") window.addEventListener("account", () => { level = null; }); // another player, another choice
const chosen = () => (level ??= mine<Progress>("/progress").then((p) => p.difficulty, () => { level = null; return undefined; }));

/** Every finished round passes through here: claim its XP and tell the page. Never fails the round. */
function paid<T>(challenge_id: string, result: T): T {
  mine<Reward>("/progress/claim", { challenge_id }).then(
    (r) => window.dispatchEvent(new CustomEvent("reward", { detail: { ...r, challenge_id } })),
    () => {},
  );
  return result;
}

/** A new account takes over what this browser earned, once; the browser then starts a fresh record. */
async function adopt(profile: Profile): Promise<Profile> {
  try {
    if (localStorage.getItem(PLAYER)) {
      // the profile is not stored yet, so send its token here
      await request("/progress/import", { player: playerId() }, { headers: { "x-csrf-token": profile.csrf }, viaSite: true });
      localStorage.removeItem(PLAYER);
    }
  } catch { /* nothing to import */ }
  return profile;
}

export const api = {
  meta: () => request<Meta>("/meta"),
  session: (id: string) => request<Session>(`/game/session/${id}`),
  // the daily knows an anonymous player by the same secret, so a cleared session cannot replay it
  start: <T = Challenge>(path: string, body: object) => (path.startsWith("/daily/") ? mine<T>(path, body) : request<T>(path, body)),
  validate: (challenge_id: string, a: Answer) =>
    request<Verdict>("/game/validate", { challenge_id, answer: a.answer, player_id: a.player_id }).then((v) => (v.round_over ? paid(challenge_id, v) : v)),
  reveal: (challenge_id: string) => request<Reveal>("/game/reveal", { challenge_id }).then((r) => paid(challenge_id, r)),
  clue: (challenge_id: string) => request<{ clues: Clue[]; total: number }>("/detective/clue", { challenge_id }),
  guess: (challenge_id: string, row: number, col: number, a: Answer) =>
    request<Grid>("/grid/guess", { challenge_id, row, col, answer: a.answer, player_id: a.player_id }).then((g) => (g.over ? paid(challenge_id, g) : g)),
  finish: (challenge_id: string) => request<Grid>("/grid/finish", { challenge_id }).then((g) => paid(challenge_id, g)),
  search: (q: string, signal: AbortSignal) => request<Hit[]>(`/players/search?q=${encodeURIComponent(q)}`, undefined, { signal }),
  dreamSearch: (challenge_id: string, slot: SlotName, q: string, signal: AbortSignal) =>
    request<Hit[]>(`/dreamteam/search?${new URLSearchParams({ challenge_id, slot, q })}`, undefined, { signal }),
  dreamFinish: (challenge_id: string) => request<LineupResult>("/dreamteam/finish", { challenge_id }).then((r) => paid(challenge_id, r)),
  level: chosen,
  setDifficulty: (difficulty: Level) => { level = Promise.resolve(difficulty); return mine<Progress>("/progress/difficulty", { difficulty }); },
  progress: () => mine<Progress>("/progress"),
  lineups: () => mine<Lineup[]>("/progress/lineups"),
  trophies: () => mine<Trophy[]>("/quests/trophies"),
  avatar: () => mine<AvatarState>("/avatar"),
  saveAvatar: (look: Look) => mine<AvatarState>("/avatar", look),
  teams: () => request<Team[]>("/teams"),
  me: () => request<Profile>("/account/me"),
  signup: (username: string, password: string) => request<Profile>("/account/signup", { username, password }).then(adopt),
  login: (username: string, password: string) => request<Profile>("/account/login", { username, password }),
  logout: () => request<void>("/account/logout", {}),
  changePassword: (password: string, new_password: string) => request<Profile>("/account/password", { password, new_password }),
  deleteAccount: (password: string) => request<void>("/account/delete", { password }),
  cards: () => request<CardSummary[]>("/ultimate/cards"),
  card: (id: string) => request<CardDetail>(`/ultimate/cards/${encodeURIComponent(id)}`),
  collection: () => mine<Collection>("/ultimate/collection", {}),
  owned: () => mine<string[]>("/ultimate/owned"),
  squad: () => mine<Squad>("/ultimate/squad", {}),
  saveSquad: (slots: Record<string, string | null>) => mine<Squad>("/ultimate/squad", { slots }),
  shop: () => mine<Shop>("/packs"),
  /** Through this website's proxy. `key` makes a retry safe: it never charges or grants twice. */
  buyPack: (pack: string, key: string) =>
    request<Opened>(`/packs/${encodeURIComponent(pack)}/buy`, {}, { headers: { "x-player": playerId(), "idempotency-key": key }, viaSite: true }),
  openFree: (id: string) => mine<Opened>(`/packs/open/${encodeURIComponent(id)}`, {}),
  convertCard: (id: string) => mine<{ gained: number; training: number }>(`/ultimate/cards/${encodeURIComponent(id)}/convert`, {}),
  upgradeCard: (id: string, to_level: number) => mine<{ level: number }>(`/ultimate/cards/${encodeURIComponent(id)}/upgrade`, { to_level }),
  board: (mode: string, period: string) => request<Board>(`/boards?${new URLSearchParams({ mode, period })}`),
};

const key = (mode: string) => `soccer-trivia-session-${mode}`;
export const storedSession = (mode: string) => { try { return sessionStorage.getItem(key(mode)); } catch { return null; } };

/** Starts a round in this tab's session; a session the server no longer knows is replaced. */
export async function startRound<T extends { session_id: string }>(mode: string, path: string, body: object): Promise<T> {
  const id = storedSession(mode);
  const next = await api.start<T>(path, { ...body, ...(id ? { session_id: id } : {}) }).catch((e) => {
    if (id && e instanceof ApiError && (e.status === 404 || e.status === 422)) return api.start<T>(path, body);
    throw e;
  });
  try { sessionStorage.setItem(key(mode), next.session_id); } catch { /* private mode: totals reset on reload */ }
  return next;
}
