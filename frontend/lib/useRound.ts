"use client";
import { useEffect, useRef, useState } from "react";
import { api, ApiError, startRound, storedSession, type Answer, type Challenge, type Level, type Reveal, type Stats } from "./api";
import { cue } from "./sound";
import { useLevel } from "./useLevel";

/** Runs one action at a time; a failure becomes `error`. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const working = useRef(false);
  const act = async (fn: () => Promise<void>) => {
    if (working.current) return;
    working.current = true; setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(e instanceof ApiError ? e : new ApiError("Something went wrong. Try again.", 0)); }
    finally { working.current = false; setBusy(false); }
  };
  return { busy, error, act };
}

/** One round at a time. `begin` replaces the plain start call (endless runs, daily rounds). */
export function useRound(mode: string, path: string, begin?: (level: Level) => Promise<Challenge | null>) {
  const [level, setLevel] = useLevel();
  const [challenge, setChallenge] = useState<Challenge | null>(null);
  const [reveal, setReveal] = useState<Reveal | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const { busy, error, act } = useAction();

  // totals are a nicety: a failed fetch never fails the action around it
  const refresh = (id: string) => api.session(id).then((s) => setStats(s.stats), () => {});
  useEffect(() => {
    const id = storedSession(mode);
    if (id) void refresh(id);
  }, [mode]);

  const show = async (c: Challenge) => {
    const r = await api.reveal(c.challenge_id);
    setReveal(r); cue("reveal");
    await refresh(c.session_id);
  };

  const startAt = (level: Level) => act(async () => {
    const c = begin ? await begin(level) : await startRound<Challenge>(mode, path, { difficulty: level, ...(path === "/game/generate" ? { mode } : {}) });
    if (!c) return; // nothing left to start: what is on screen stays
    setChallenge(c); setReveal(null); setNote(null);
    await refresh(c.session_id);
  });

  const start = () => startAt(level);
  // Play random on the home page arrives with ?play: start at once
  useEffect(() => {
    if (!new URLSearchParams(window.location.search).has("play")) return;
    window.history.replaceState(null, "", window.location.pathname);
    void api.level().then((d) => startAt(d ?? "medium"));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const submit = (a: Answer) => void act(async () => {
    const c = challenge;
    if (!c || reveal) return;
    let v;
    try { v = await api.validate(c.challenge_id, a); } catch (e) {
      // the server already ended the round: show its reveal instead of failing forever
      if (e instanceof ApiError && e.status === 409) return show(c);
      throw e;
    }
    const ok = v.result === "correct";
    const left = v.attempts_left != null && !v.round_over ? ` ${v.attempts_left} ${v.attempts_left === 1 ? "guess" : "guesses"} left.` : "";
    setStats(v.stats); cue(ok ? (v.stats.streak >= 3 ? "streak" : "correct") : "wrong");
    setNote({ ok, text: ok ? `Correct. +${v.points} points.` : `${v.player?.name ?? a.label}: ${v.message}${left}` });
    setChallenge({ ...c, attempts_left: v.attempts_left });
    if (v.reveal) setReveal(v.reveal);
    else if (v.round_over) await show(c);
  });

  const giveUp = () => void act(async () => { if (challenge) { setNote(null); await show(challenge); } });
  const reset = () => { setChallenge(null); setReveal(null); setNote(null); };

  return { level, setLevel, challenge, reveal, stats, note, busy, error, start, submit, giveUp, reset, act };
}
export type Round = ReturnType<typeof useRound>;
