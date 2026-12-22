"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import Avatar from "@/components/avatar/Avatar";
import { ErrorPanel } from "@/components/Game";
import { signedIn } from "@/lib/account";
import { api, ApiError, type Board } from "@/lib/api";
import { boardModes } from "@/lib/boards";

export default function Boards() {
  const [mode, setMode] = useState("daily");
  const [period, setPeriod] = useState<"daily" | "all">("daily");
  const [board, setBoard] = useState<Board | null>(null);
  const [anonymous, setAnonymous] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const latest = useRef(0);

  const load = useCallback(async () => {
    const mine = ++latest.current;
    setBoard(null); setError(null); setAnonymous(!signedIn());
    try {
      const b = await api.board(mode, period);
      if (mine === latest.current) setBoard(b);
    } catch (e) {
      if (mine === latest.current) setError(e as ApiError);
    }
  }, [mode, period]);
  useEffect(() => { void load(); }, [load]); // eslint-disable-line react-hooks/set-state-in-effect

  const you = board?.you;
  return (
    <>
      <div className="card">
        <div className="field"><label htmlFor="mode">Mode</label>
          <select id="mode" value={mode} onChange={(e) => setMode(e.target.value)}>
            {Object.entries(boardModes).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select></div>
        <fieldset>
          <legend>Period</legend>
          <div className="radios">
            {([["daily", "Daily"], ["all", "All-time"]] as const).map(([k, v]) => (
              <label key={k}><input type="radio" name="period" checked={period === k} onChange={() => setPeriod(k)} />{v}</label>
            ))}
          </div>
        </fieldset>
      </div>
      <ErrorPanel error={error} onRetry={load} />
      {!board && !error && <p className="muted">Loading</p>}
      {board && board.entries.length === 0 && <p className="muted">No scores {period === "daily" ? "today" : "yet"}. The first one takes the top spot.</p>}
      {board && board.entries.length > 0 && (
        <div className="tablewrap" tabIndex={0} role="region" aria-label="Leaderboard">
          <table className="data">
            <thead><tr><th scope="col">Rank</th><th scope="col">Player</th><th scope="col" className="n">Points</th></tr></thead>
            <tbody>{board.entries.map((r) => (
              <tr key={r.username} className={r.username === you?.username ? "mine" : undefined}>
                <td className="num">{r.rank}</td>
                <th scope="row">{r.avatar && <Avatar look={r.avatar} size={32} />} {r.username}{r.username === you?.username && " (you)"}</th>
                <td className="n">{r.score.toLocaleString("en-US")}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      {you && <p>Your rank: <strong className="num">{you.rank}</strong> with <strong className="num">{you.score.toLocaleString("en-US")}</strong> points.</p>}
      {anonymous && <p><Link href="/account">Log in or create an account</Link> to appear here.</p>}
    </>
  );
}
