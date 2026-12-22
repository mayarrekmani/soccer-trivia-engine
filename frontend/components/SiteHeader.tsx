"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import Icon from "./Icon";
import { cue, isMuted, setMuted } from "@/lib/sound";

export default function SiteHeader() {
  const [theme, setTheme] = useState<"light" | "dark" | null>(null);
  const [muted, setMute] = useState(false);
  useEffect(() => { setMute(isMuted()); }, []); // eslint-disable-line react-hooks/set-state-in-effect
  const toggleSound = () => { setMuted(!muted); setMute(!muted); if (muted) cue("correct"); };
  useEffect(() => {
    const t = document.documentElement.dataset.theme;
    setTheme(t === "light" || t === "dark" ? t : matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"); // eslint-disable-line react-hooks/set-state-in-effect
  }, []);
  const toggle = () => {
    const n = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = n;
    try { localStorage.setItem("theme", n); } catch { /* private mode: theme just won't persist */ }
    setTheme(n);
  };
  return (
    <header className="bar">
      <div className="wrap">
        <Link href="/" className="brand">Soccer Trivia Engine</Link>
        <button type="button" className="iconbtn" onClick={toggleSound} aria-label="Sound" aria-pressed={!muted}>
          <Icon name={muted ? "mute" : "sound"} />
        </button>
        <button type="button" className="iconbtn" onClick={toggle} aria-label="Dark theme" aria-pressed={theme === "dark"}>
          <Icon name={theme === "dark" ? "moon" : "sun"} />
        </button>
      </div>
    </header>
  );
}
