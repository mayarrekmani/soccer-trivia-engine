import { existsSync } from "node:fs";

import { join } from "node:path";

// Defaults are fixed so `npm run e2e` is one command; override all three to run two e2e runs at once.
export const API_PORT = Number(process.env.E2E_API_PORT ?? 8100);
export const WEB_PORT = Number(process.env.E2E_WEB_PORT ?? 3100);
export const API = `http://localhost:${API_PORT}`;
export const E2E_DB = process.env.E2E_DB ?? "trivia_e2e"; // must start with trivia_e2e (the seed refuses anything else)
export const backendDir = join(__dirname, "..", "..", "backend");
const win = process.platform === "win32";
const venvPy = join(backendDir, ".venv", win ? "Scripts" : "bin", win ? "python.exe" : "python");
/** The venv's Python when there is one; plain `python` in CI. */
export const PY = existsSync(venvPy) ? venvPy : "python";
// The e2e build is made with the e2e API address, so no request rewriting is needed.

/** DATABASE_URL pointing at the e2e database on the same server as the development one. */
export function e2eDatabaseUrl(): string {
  const raw = process.env.DATABASE_URL ?? "postgresql+psycopg://trivia:trivia@localhost:5434/soccer";
  return raw.replace(/\/[^/?]+(\?.*)?$/, `/${E2E_DB}$1`);
}

