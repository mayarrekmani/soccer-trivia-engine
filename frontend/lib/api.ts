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
export type DailyState = { date: string; seconds_to_next: number; rounds: { done: boolean; solved: boolean }[]; stats: Stats | null };
export type SlotName = "GK" | "DEF1" | "DEF2" | "MID1" | "MID2" | "FWD1" | "FWD2" | "FLEX";
export type Wedge = { tag: string; group: string; label: string; full: string };
export type Spin = {
  challenge_id: string; session_id: string; constraint: { label: string } | null; wheel: { wedges: Wedge[]; landed: number } | null;
  picks: Partial<Record<SlotName, { name: string }>>; respins: number; rules_text: string;
};
export type SpinPick = Spin & { ok: boolean; reason: string | null; value: number | null; share: number | null };
export type LineupRow = { slot: SlotName; name: string | null; value: number };
export type LineupResult = { percent: number; grade: string; points: number; lineup: LineupRow[]; optimal: LineupRow[] };

export const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

// What a player reads when the API refuses something; its developer strings never show.
function friendly(detail: unknown, status: number): string {
  if (detail === "No licensed player photos are loaded yet.") return "Photo rounds are not open yet because no licensed player photos are loaded. Try another mode.";
  if (detail === "no_valid_combination") return "No round fits this difficulty. Choose another one and start again.";
  if (detail === "round already over") return "That round is already over. Start the next one.";
  if (status === 429) return "Too many tries. Wait a minute, then try again.";
  if (status >= 500) return "The game server had a problem. Try again in a moment.";
  return "That did not work. Reload the page and try again.";
}

async function request<T>(path: string, body?: object, signal?: AbortSignal): Promise<T> {
  let r: Response;
  try {
    r = await fetch(BASE + path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal } : { signal });
  } catch {
    throw new ApiError("Cannot reach the game server. It may be waking up; try again in a moment.", 0);
  }
  if (!r.ok) {
    const detail = await r.json().then((j) => j.detail, () => null);
    throw new ApiError(friendly(detail, r.status), r.status);
  }
  return (await r.json()) as T;
}

export const api = {
  meta: () => request<Meta>("/meta"),
  session: (id: string) => request<{ stats: Stats }>(`/game/session/${id}`),
  start: <T = Challenge>(path: string, body: object) => request<T>(path, body),
  validate: (challenge_id: string, a: Answer) => request<Verdict>("/game/validate", { challenge_id, answer: a.answer, player_id: a.player_id }),
  reveal: (challenge_id: string) => request<Reveal>("/game/reveal", { challenge_id }),
  clue: (challenge_id: string) => request<{ clues: Clue[]; total: number }>("/detective/clue", { challenge_id }),
  guess: (challenge_id: string, row: number, col: number, a: Answer) => request<Grid>("/grid/guess", { challenge_id, row, col, answer: a.answer, player_id: a.player_id }),
  finish: (challenge_id: string) => request<Grid>("/grid/finish", { challenge_id }),
  search: (q: string, signal: AbortSignal) => request<Hit[]>(`/players/search?q=${encodeURIComponent(q)}`, undefined, signal),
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
