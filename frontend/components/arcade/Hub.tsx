"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, type DailyState } from "@/lib/api";
import { useArcade } from "@/lib/arcade";
import { modes } from "@/lib/modes";
import DifficultyPicker from "../DifficultyPicker";
import Quests from "./Quests";
import XpBar from "./XpBar";

const RANDOM = ["/who", "/detective", "/connections", "/milestones"];

/** The player's part of the home page: play, level, streaks, quests, and the eight modes. */
export default function Hub() {
  const { progress: p, shop } = useArcade();
  const router = useRouter();
  const [daily, setDaily] = useState<number | null>(null); // rounds done today
  const [recent, setRecent] = useState<string[]>([]);
  useEffect(() => {
    let id: string | null = null;
    try { id = localStorage.getItem("soccer-trivia-daily"); } catch { /* private mode */ }
    api.start<DailyState>("/daily/state", id ? { session_id: id } : {})
      .then((d) => setDaily(d.rounds.filter((r) => r.done).length), () => {});
    api.trophies().then((all) => setRecent(all.filter((a) => a.earned)
      .sort((a, b) => b.earned!.localeCompare(a.earned!)).slice(0, 3).map((a) => a.title)), () => {});
  }, []);
  // the card arrives after the page, so the browser's own jump to it finds nothing
  const loaded = !!p;
  useEffect(() => { if (loaded && location.hash === "#progress") document.getElementById("progress")?.scrollIntoView(); }, [loaded]);
  const best = Math.max(0, ...Object.values(p?.modes ?? {}).map((m) => m.best_xp));
  // a first visit starts on the photo round, the quickest first reward
  const play = () => router.push(`${p?.rounds ? RANDOM[Math.floor(Math.random() * RANDOM.length)] : RANDOM[0]}?play=1`);
  return (
    <>
      <section className="card" aria-label="Your game">
        {shop?.waiting?.some((w) => w.id === "starter") && <p><Link href="/packs">Open your first pack!</Link> A free Starter pack is waiting.</p>}
        <button type="button" className="btn play-random" onClick={play}>Play random</button>
        <DifficultyPicker />
        {daily !== null && <p><Link href="/daily">Daily Challenge</Link>: {daily} of 3 rounds done today.</p>}
      </section>
      <ul className="modes">
        {modes.map((m) => (
          <li key={m.href}>
            <Link href={m.href}>
              <h2>{m.title}</h2><span>{m.text}</span>
              {p && <strong className="small">{p.modes[m.mode] ? `Best round: ${p.modes[m.mode].best_xp} XP` : "New!"}</strong>}
            </Link>
          </li>
        ))}
      </ul>
      {/* below the modes: it loads late and would push them down */}
      {p && (
        <section className="card" id="progress" aria-label="Your progress details">
          <h2>Level {p.level}, {p.title}</h2>
          <XpBar p={p} />
          <dl className="stats">
            <div><dt>Day streak</dt><dd>{p.day_streak}</dd></div>
            <div><dt>Streak freezes</dt><dd>{p.freezes}</dd></div>
            <div><dt>Best round</dt><dd>{best} XP</dd></div>
            <div><dt>Best run</dt><dd>{p.best_streak}</dd></div>
          </dl>
          {!!p.quests?.length && <><h3>Quests</h3><Quests quests={p.quests} /></>}
          {recent.length > 0 && <p>Latest achievements: {recent.join(", ")}. <Link href="/profile">Trophy case</Link></p>}
        </section>
      )}
    </>
  );
}
