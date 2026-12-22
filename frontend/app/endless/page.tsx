"use client";
import { useEffect, useState } from "react";
import { Setup } from "@/components/Game";
import RoundFrame from "@/components/RoundFrame";
import { api, type Level, type Run } from "@/lib/api";
import { useRound } from "@/lib/useRound";

export default function Endless() {
  // shortcut: a reload starts a new run; keep the session in sessionStorage if players ask to resume
  const [run, setRun] = useState<Run | null>(null);
  const begin = async (level: Level) => {
    const next = await api.start<Run>("/endless/next", run?.lives ? { session_id: run.session_id } : { difficulty: level });
    setRun(next);
    return next.challenge; // null: the last life was already gone
  };
  const r = useRound("endless", "/endless/next", begin);
  const id = run?.session_id;
  // lives and score after the round come from the server
  useEffect(() => {
    if (r.reveal && id) void api.start<Run>("/endless/state", { session_id: id }).then((s) => setRun(s), () => {});
  }, [r.reveal, id]);
  const over = run?.lives === 0;

  return (
    <RoundFrame
      round={r}
      title="Endless"
      pass="Pass (costs a life)"
      top={run && (
        <dl className="scorebug" aria-label="Run">
          <div><dt>Lives</dt><dd>{run.lives}/3</dd></div>
          <div><dt>Question</dt><dd>{run.step}</dd></div>
          <div><dt>Score</dt><dd>{run.score}</dd></div>
          <div><dt>Next pays</dt><dd>x{run.multiplier}</dd></div>
        </dl>
      )}
      setup={<Setup intro="Three lives, one guess per question. Questions get harder, and every correct answer in a row is worth more." legend="Hardest questions" start="Start run"
        level={r.level} onLevel={r.setLevel} onStart={r.start} busy={r.busy} />}
      actions={over ? (
        <>
          <p><strong>Run over: {run.score} points.</strong> {run.correct} correct, longest streak {run.best_streak}.</p>
          <button type="button" className="btn" data-next onClick={r.start} disabled={r.busy}>New run</button>
          <button type="button" className="btn ghost" onClick={() => { setRun(null); r.reset(); }}>Change difficulty</button>
        </>
      ) : <button type="button" className="btn" data-next onClick={r.start} disabled={r.busy}>Next question</button>}
    />
  );
}
