"use client";
import { useCallback, useEffect, useState } from "react";
import { ErrorPanel } from "@/components/Game";
import { api, ApiError, storedSession, type Session } from "@/lib/api";
import { modes } from "@/lib/modes";

const title = (m: string) => modes.find((x) => x.mode === (m === "grid_cell" ? "grid" : m))?.title ?? m;
const dailySession = () => { try { return localStorage.getItem("soccer-trivia-daily"); } catch { return null; } };

export default function History() {
  const [data, setData] = useState<Session[] | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const load = useCallback(() => {
    setError(null);
    const ids = modes.map((m) => (m.mode === "daily" ? dailySession() : storedSession(m.mode))).filter((x): x is string => !!x);
    Promise.all(ids.map((id) => api.session(id).catch((e) => (e instanceof ApiError && e.status === 404 ? null : Promise.reject(e)))))
      .then((all) => setData(all.filter((x): x is Session => !!x)), (e) => setError(e instanceof ApiError ? e : new ApiError("Could not load history.", 0)));
  }, []);
  useEffect(() => { load(); }, [load]); // eslint-disable-line react-hooks/set-state-in-effect

  if (error) return <><h1>History</h1><ErrorPanel error={error} onRetry={load} /></>;
  if (!data) return <><h1>History</h1><p className="muted">Loading</p></>;
  const rounds = data.flatMap((s) => s.history).sort((a, b) => b.created_at.localeCompare(a.created_at));
  const total = data.reduce((a, s) => ({ score: a.score + s.stats.score, best: Math.max(a.best, s.stats.best_streak), correct: a.correct + s.stats.correct, attempts: a.attempts + s.stats.attempts }), { score: 0, best: 0, correct: 0, attempts: 0 });
  return (
    <>
      <h1>History</h1>
      <section className="stack" aria-labelledby="h-session">
        <h2 id="h-session">This session</h2>
        {rounds.length === 0 ? <p className="muted">No rounds yet. Play a mode and your rounds show up here.</p> : (
          <>
            <p className="num">Score {total.score}, best streak {total.best}, {total.correct} correct of {total.attempts} attempts.</p>
            <div className="tablewrap" tabIndex={0} role="region" aria-label="Rounds played"><table className="data">
              <caption>Rounds played in this browser session</caption>
              <thead><tr><th scope="col">Mode</th><th scope="col">Difficulty</th><th scope="col">Status</th><th scope="col">Answers</th><th scope="col" className="n">Points</th></tr></thead>
              <tbody>{rounds.map((r) => (
                <tr key={r.challenge_id}><th scope="row">{title(r.mode)}</th><td>{r.difficulty}</td><td>{r.status === "open" ? "Open" : "Finished"}</td>
                  <td>{r.answers.length ? r.answers.map((a) => `${a.submitted} (${a.result.replace("_", " ")})`).join(", ") : "None"}</td><td className="n">{r.points}</td></tr>
              ))}</tbody>
            </table></div>
          </>
        )}
      </section>
    </>
  );
}
