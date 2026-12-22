"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import Boards from "@/components/Boards";
import { api, type Lineup, type Trophy } from "@/lib/api";
import { useArcade } from "@/lib/arcade";
import { modes } from "@/lib/modes";

export default function Hall() {
  const { progress: p } = useArcade();
  const [lineups, setLineups] = useState<Lineup[]>([]);
  const [trophies, setTrophies] = useState<Trophy[]>([]);
  useEffect(() => { api.lineups().then(setLineups, () => {}); api.trophies().then(setTrophies, () => {}); }, []);

  const records = Object.entries(p?.modes ?? {});
  // the rarest earned first; unknown rarity sorts last
  const top = trophies.filter((t) => t.earned).sort((a, b) => (a.rarity ?? 101) - (b.rarity ?? 101)).slice(0, 6);

  return (
    <>
      <h1>Hall of Fame</h1>
      <section className="card">
        <h2>Your records</h2>
        {!p ? <p className="muted">Loading</p> : records.length === 0 ? <p>No records yet. <Link href="/">Play a round</Link> to set one.</p> : (
          <div className="tablewrap" tabIndex={0} role="region" aria-label="Your records"><table className="data">
            <thead><tr><th scope="col">Mode</th><th scope="col" className="n">Rounds</th><th scope="col" className="n">Correct</th><th scope="col" className="n">Best XP</th><th scope="col" className="n">Best run</th></tr></thead>
            <tbody>{records.map(([k, m]) => (
              <tr key={k}><th scope="row">{modes.find((x) => x.mode === k)?.title ?? k}</th><td className="n">{m.rounds}</td><td className="n">{m.correct}</td><td className="n">{m.best_xp}</td><td className="n">{m.best_streak}</td></tr>
            ))}</tbody>
          </table></div>
        )}
      </section>
      {lineups.length > 0 && (
        <section className="card" aria-labelledby="line-h">
          <h2 id="line-h">Best Dream Teams</h2>
          <ol className="lineups">{lineups.map((l, i) => (
            <li key={i}><strong className="num">{l.grade}, {l.percent}%</strong> <span className="small">{l.players.join(", ")}</span></li>
          ))}</ol>
        </section>
      )}
      {top.length > 0 && (
        <section className="card" aria-labelledby="ach-h">
          <h2 id="ach-h">Top achievements</h2>
          <ul className="trophies">{top.map((t) => (
            <li key={t.title} className="got"><strong>{t.title}</strong><span className="small">{t.text}</span></li>
          ))}</ul>
        </section>
      )}
      <h2>Leaderboards</h2>
      <Boards />
    </>
  );
}
