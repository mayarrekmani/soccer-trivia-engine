"use client";
import { useCallback, useEffect, useState } from "react";
import { ErrorPanel } from "@/components/Game";
import RoundFrame from "@/components/RoundFrame";
import { api, ApiError, type Challenge, type DailyState } from "@/lib/api";
import { useAction, useRound } from "@/lib/useRound";

const KEY = "soccer-trivia-daily"; // localStorage: the same rounds after closing the tab
const stored = () => { try { return localStorage.getItem(KEY); } catch { return null; } };

/** Calls with the stored session, and once more without it when the server no longer has it. */
async function withSession<T>(path: string, body: object = {}): Promise<T> {
  const id = stored();
  try { return await api.start<T>(path, { ...body, ...(id ? { session_id: id } : {}) }); } catch (e) {
    if (id && e instanceof ApiError && e.status === 404) return api.start<T>(path, body);
    throw e;
  }
}

export default function Daily() {
  const [state, setState] = useState<DailyState | null>(null);
  const { error, act } = useAction();
  const load = useCallback(() => void act(async () => setState(await withSession<DailyState>("/daily/state"))), []); // eslint-disable-line react-hooks/exhaustive-deps
  const next = state ? state.rounds.findIndex((x) => !x.done) : -1;
  const r = useRound("daily", "/daily/start", async () => {
    const c = await withSession<Challenge>("/daily/start", { index: next }).catch((e) => { load(); throw e; });
    try { localStorage.setItem(KEY, c.session_id); } catch { /* private mode: the day is not remembered */ }
    return c;
  });
  useEffect(() => { load(); }, [load, r.reveal]);
  const wait = state ? `${Math.floor(state.seconds_to_next / 3600)} h ${Math.floor((state.seconds_to_next % 3600) / 60)} min` : "";

  return (
    <RoundFrame
      round={r}
      title="Daily Challenge"
      top={state && (
        <>
          <p>{state.date}. Score <strong>{state.stats?.score ?? 0}</strong>.{!!state.streak && <> Daily streak <strong>{state.streak}</strong>.</>}</p>
          <ol className="days" aria-label="Today's rounds">
            {state.rounds.map((x, i) => <li key={i} className={x.done ? (x.solved ? "won" : "lost") : ""}>Round {i + 1}<strong>{x.done ? (x.solved ? "Solved" : "Missed") : "To play"}</strong></li>)}
          </ol>
        </>
      )}
      setup={
        <>
          <ErrorPanel error={error} />
          {error && <div><button type="button" className="btn" onClick={load}>Try again</button></div>}
          {state && (
            <section className="card">
              {next >= 0 ? (
                <>
                  <p>Everyone gets the same three rounds today, and each can be played once.</p>
                  <div><button type="button" className="btn" onClick={r.start} disabled={r.busy}>Play round {next + 1}</button></div>
                </>
              ) : (
                <>
                  <h2>Done for today</h2>
                  <p>You solved {state.rounds.filter((x) => x.solved).length} of {state.rounds.length}. New rounds in {wait}.</p>
                </>
              )}
            </section>
          )}
        </>
      }
      actions={<button type="button" className="btn" data-next onClick={r.reset}>Continue</button>}
    />
  );
}
