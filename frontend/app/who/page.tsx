"use client";
import AnswerInput from "@/components/AnswerInput";
import { Photo } from "@/components/Game";
import RoundFrame from "@/components/RoundFrame";
import { BASE } from "@/lib/api";
import { useRound } from "@/lib/useRound";

export default function Who() {
  const r = useRound("player_identification", "/game/generate");
  const c = r.challenge;
  return (
    <RoundFrame round={r} title="Who's That Player?" intro="Name the player in the photo. Easy gives you four names to choose from.">
      {c && !r.reveal && (
        <div className="duo">
          {c.headshot_url && c.photo_credit && <Photo src={BASE + c.headshot_url} alt="Photo of the mystery player" credit={c.photo_credit} />}
          <div className="stack">
            {c.choices
              ? <div className="choices" role="group" aria-label="Choose the player">
                  {c.choices.map((n) => <button key={n} type="button" className="btn ghost" disabled={r.busy} onClick={() => r.submit({ answer: n, label: n })}>{n}</button>)}
                </div>
              : <AnswerInput onSubmit={r.submit} busy={r.busy} />}
            <p className="muted small">{c.attempts_left} {c.attempts_left === 1 ? "guess" : "guesses"} left</p>
            <div><button type="button" className="btn ghost" onClick={r.giveUp} disabled={r.busy}>Give up</button></div>
          </div>
        </div>
      )}
    </RoundFrame>
  );
}
