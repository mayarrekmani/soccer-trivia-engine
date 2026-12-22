"use client";
import { useState } from "react";
import RewardSlot from "@/components/arcade/RewardSlot";
import AnswerInput from "@/components/AnswerInput";
import { ErrorPanel, FocusHeading, Scorebar, Setup } from "@/components/Game";
import { api, startRound, type Answer, type Grid } from "@/lib/api";
import { cue } from "@/lib/sound";
import { useLevel } from "@/lib/useLevel";
import { useAction } from "@/lib/useRound";

// on a phone the answer box opens below the board
const inView = (el: HTMLElement | null) => el?.scrollIntoView({ block: "nearest" });

export default function GridPage() {
  const [level, setLevel] = useLevel();
  const [grid, setGrid] = useState<Grid | null>(null);
  const [at, setAt] = useState<[number, number] | null>(null);
  const { busy, error, act } = useAction();

  const start = () => void act(async () => { setGrid(await startRound<Grid>("grid", "/grid/start", { difficulty: level })); setAt(null); });
  const guess = (a: Answer) => void act(async () => {
    if (!grid || !at) return;
    const next = await api.guess(grid.challenge_id, at[0], at[1], a);
    cue(next.result === "correct" ? "correct" : "wrong");
    setGrid(next);
  });
  const finish = () => void act(async () => { if (grid) setGrid(await api.finish(grid.challenge_id)); });

  const cell = (r: number, c: number) => grid!.cells[r * 3 + c];
  const name = (r: number, c: number) => `${grid!.rows[r].label} and ${grid!.cols[c].label}`;
  const open = grid && at && !grid.over && !cell(...at).player_id;
  const missed = grid?.over ? grid.cells.filter((c) => !c.player_id) : [];

  return (
    <>
      <h1>Grid</h1>
      <Scorebar stats={grid?.stats ?? null} streak={false} />
      <ErrorPanel error={error} />
      {!grid && <Setup intro="Nine squares, nine guesses. Each square needs a player who meets both its row and its column. The fewer players fit a square, the more it is worth." level={level} onLevel={setLevel} onStart={start} busy={busy} />}
      {grid && (
        <div className="stack" key={grid.challenge_id}>
          <p className="muted small">{grid.over ? "Round over." : `${grid.guesses_left} guesses left.`} {grid.rules_text}</p>
          <table className="board">
            <caption className="sr-only">Grid: choose a square, then name a player for its row and column</caption>
            <thead><tr><td />{grid.cols.map((c) => <th key={c.label} scope="col">{c.label}</th>)}</tr></thead>
            <tbody>
              {grid.rows.map((row, r) => (
                <tr key={row.label}>
                  <th scope="row">{row.label}</th>
                  {grid.cols.map((col, c) => {
                    const got = cell(r, c);
                    const picked = at?.[0] === r && at[1] === c && !grid.over;
                    return (
                      <td key={col.label}>
                        {got.player_id ? (
                          <div className="square done"><strong>{got.name}</strong><span>+{got.points}, {got.eligible} fit</span></div>
                        ) : (
                          <button type="button" className={`square ${picked ? "on" : ""}`} disabled={grid.over} aria-pressed={picked}
                            aria-label={`${name(r, c)}: empty${got.eligible != null ? `, ${got.eligible} fit` : ""}`} onClick={() => setAt([r, c])}>
                            {got.eligible != null ? `${got.eligible} fit` : "+"}
                          </button>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
          {open && <div ref={inView}><AnswerInput key={`${at[0]},${at[1]}`} label={`Player for ${name(...at)}`} busy={busy} onSubmit={guess} /></div>}
          <p role="status" className={`status ${grid.result === "correct" ? "ok" : grid.result ? "bad" : ""}`}>{grid.message ?? (grid.over || at ? "" : "Choose a square.")}</p>
          {!grid.over && <div><button type="button" className="btn ghost" onClick={finish} disabled={busy}>Give up</button></div>}
          {grid.over && (
            <section className="card over" aria-label="Round over">
              <FocusHeading>Round over</FocusHeading>
              <RewardSlot id={grid.challenge_id} />
              <div className="row">
                <button type="button" className="btn" data-next onClick={start} disabled={busy}>New grid</button>
                <button type="button" className="btn ghost" onClick={() => setGrid(null)}>Change difficulty</button>
              </div>
              {missed.length > 0 && <h3>Some who fit</h3>}
              {missed.map((c) => <p key={`${c.row},${c.col}`}><strong>{name(c.row, c.col)}:</strong> {c.examples?.join(", ")}</p>)}
            </section>
          )}
        </div>
      )}
    </>
  );
}
