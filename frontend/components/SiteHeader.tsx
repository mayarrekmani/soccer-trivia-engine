"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import Icon from "./Icon";
import { remember, signedIn } from "@/lib/account";
import { api, ApiError } from "@/lib/api";
import { modes } from "@/lib/modes";
import { cue, isMuted, setMuted } from "@/lib/sound";

const YOU = [
  { href: "/packs", title: "Packs" }, { href: "/collection", title: "Album" }, { href: "/squad", title: "Squad" }, { href: "/ultimate", title: "Card list" },
  { href: "/profile", title: "Profile" }, { href: "/hall", title: "Hall of Fame" }, { href: "/leaderboard", title: "Leaderboard" },
  { href: "/history", title: "History" }, { href: "/account", title: "Account" },
];

export default function SiteHeader() {
  const path = usePathname();
  const [theme, setTheme] = useState<"light" | "dark" | null>(null);
  const [muted, setMute] = useState(false);
  useEffect(() => { setMute(isMuted()); }, []); // eslint-disable-line react-hooks/set-state-in-effect
  useEffect(() => { // a sign-in that ended elsewhere or expired must not look signed in
    if (signedIn()) api.me().catch((e) => { if (e instanceof ApiError && e.status === 401) remember(null); });
  }, []);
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
  const links = (list: { href: string; title: string }[]) =>
    list.map((l) => <Link key={l.href} href={l.href} aria-current={path === l.href ? "page" : undefined}>{l.title}</Link>);
  return (
    <header className="bar">
      <div className="wrap">
        <Link href="/" className="brand">Soccer Trivia Engine</Link>
        <nav aria-label="Modes" className="nav nav-wide">{links(modes)}</nav>
        <nav aria-label="Your game" className="nav nav-you">{links(YOU)}</nav>
        <details className="menu" key={path}>
          <summary className="iconbtn" aria-label="Menu"><Icon name="menu" /></summary>
          <nav aria-label="All pages" className="nav">{links([...modes, ...YOU])}</nav>
        </details>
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
