"use client";
import { useState } from "react";
import AnswerInput from "@/components/AnswerInput";
import { Photo } from "@/components/Game";
import RoundFrame from "@/components/RoundFrame";
import { api, BASE, type Clue } from "@/lib/api";
import { useRound } from "@/lib/useRound";

export default function Detective() {
  const r = useRound("career_detective", "/detective/start");
  const c = r.challenge;
  const [more, setMore] = useState<{ id: string; clues: Clue[]; total: number } | null>(null);
  const mine = more && more.id === c?.challenge_id ? more : null;
  const clues = mine?.clues ?? c?.clues ?? [];
  const last = !!mine && mine.clues.length === mine.total;
  const ask = () => void r.act(async () => { if (c && !last) setMore({ id: c.challenge_id, ...(await api.clue(c.challenge_id)) }); });

  return (
    <RoundFrame round={r} title="Career Detective" intro="One hidden player. Ask for clues one at a time and guess whenever you like. Fewer clues score more.">
      {c && (
        <ol className="clues" aria-live="polite">
          {clues.map((k) => (
            <li key={k.kind}>
              <h3>{k.title}</h3>
              {k.lines.map((l) => <p key={l}>{l}</p>)}
              {k.image && k.credit && !r.reveal && <Photo src={BASE + k.image} alt="Photo of the mystery player" credit={k.credit} />}
            </li>
          ))}
        </ol>
      )}
      {c && !r.reveal && (
        <>
          <div className="row">
            {/* aria-disabled keeps keyboard focus on the button between clues */}
            <button type="button" className="btn" onClick={ask} aria-disabled={r.busy || last}>Next clue</button>
            <button type="button" className="btn ghost" onClick={r.giveUp} disabled={r.busy}>Give up</button>
          </div>
          {last && <p className="muted small">That was the last clue.</p>}
          <AnswerInput key={c.challenge_id} onSubmit={r.submit} busy={r.busy} />
          <p className="muted small">{c.attempts_left} guesses left</p>
        </>
      )}
    </RoundFrame>
  );
}
