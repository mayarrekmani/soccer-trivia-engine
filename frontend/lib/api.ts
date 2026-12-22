export type Meta = { imported_at: string; players: number; features: string[] };

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

async function get<T>(path: string): Promise<T> {
  const r = await fetch(BASE + path);
  if (!r.ok) throw new ApiError(`Request failed (${r.status})`, r.status);
  return (await r.json()) as T;
}

export const api = { meta: () => get<Meta>("/meta") };
