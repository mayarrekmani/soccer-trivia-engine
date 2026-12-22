"use client";
import { useState } from "react";
import AnswerInput from "@/components/AnswerInput";
import { ErrorPanel, FocusHeading, Setup } from "@/components/Game";
import PrizeWheel from "@/components/PrizeWheel";
import { api, BASE, startRound, type Answer, type Hit, type Level, type LineupResult, type LineupRow, type SlotName, type Spin, type SpinPick } from "@/lib/api";
import { cue } from "@/lib/sound";
import { useAction } from "@/lib/useRound";

const PACKS = [["club", "Clubs"], ["country", "Countries"], ["league", "Leagues"], ["letter", "Last name letters"], ["decade", "Decades"], ["position", "Positions"], ["theme", "Name themes"], ["number", "Shirt numbers"], ["mixed", "Mixed"]];
const SLOTS: SlotName[] = ["GK", "DEF1", "DEF2", "MID1", "MID2", "FWD1", "FWD2", "FLEX"];
const role = (s: SlotName) => s.replace(/\d/, "");

function Table({ title, rows }: { title: string; rows: LineupRow[] }) {
  return (
    <table className="data">
      <caption>{title}</caption>
      <thead><tr><th scope="col">Slot</th><th scope="col">Player</th><th scope="col" className="n">Score</th></tr></thead>
      <tbody>{rows.map((r) => <tr key={r.slot}><th scope="row">{role(r.slot)}</th><td>{r.name ?? "Empty"}</td><td className="n">{r.value}</td></tr>)}</tbody>
    </table>
  );
}

export default function DreamTeam() {
  const [pack, setPack] = useState("club");
  const [level, setLevel] = useState<Level>("medium");
  const [game, setGame] = useState<Spin | null>(null);
  const [slot, setSlot] = useState<SlotName>("GK");
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [result, setResult] = useState<LineupResult | null>(null);
  const [shown, setShown] = useState(""); // the spin the wheel has finished showing
  const [auto, setAuto] = useState(false); // a re-spin turns by itself
  const { busy, error, act } = useAction();

  const filled = game ? Object.keys(game.picks).length : 0;
  const spinId = game ? `${game.challenge_id}:${filled}:${game.respins}` : "";
  const open = !!game?.constraint && shown === spinId;

  const start = () => void act(async () => {
    const g = await startRound<Spin>("dream_team", "/dreamteam/spin/start", { pack, difficulty: level });
    setGame(g); setShown(""); setAuto(false); setSlot("GK"); setNote(null); setResult(null);
  });
  const finish = () => void act(async () => {
    if (!game) return;
    setResult(await api.start<LineupResult>("/dreamteam/finish", { challenge_id: game.challenge_id }));
    cue("end");
  });
  const pick = (a: Answer) => void act(async () => {
    if (!game) return;
    const r = await api.start<SpinPick>("/dreamteam/spin/pick", { challenge_id: game.challenge_id, slot, answer: a.answer, player_id: a.player_id });
    cue(r.ok ? "correct" : "wrong");
    if (r.ok) setAuto(false);
    setGame(r);
    setNote({ ok: r.ok, text: r.ok ? `${r.picks[slot]?.name} at ${role(slot)}: ${r.value} points, ${r.share}% of the best there.` : (r.reason ?? "Not allowed.") });
    const free = SLOTS.find((s) => !r.picks[s]);
    if (r.ok && free) setSlot(free);
  });
  const respin = () => void act(async () => {
    if (!game) return;
    const next = await api.start<Spin>("/dreamteam/spin/respin", { challenge_id: game.challenge_id });
    setAuto(true); setGame(next); setNote(null);
  });
  const search = (q: string, signal: AbortSignal) =>
    fetch(`${BASE}/dreamteam/search?challenge_id=${game?.challenge_id}&slot=${slot}&q=${encodeURIComponent(q)}`, { signal })
      .then((x) => { if (!x.ok) throw new Error(); return x.json() as Promise<Hit[]>; });

  return (
    <>
      <h1>Dream Team</h1>
      <ErrorPanel error={error} />
      {!game && (
        <Setup intro="Eight picks. The wheel spins before each one, and your player must fit where it lands. Choose which slot to fill. You have two re-spins."
          level={level} onLevel={setLevel} onStart={start} busy={busy} start="Start the draft">
          <label className="stack">Wheel pack
            <select value={pack} onChange={(e) => setPack(e.target.value)}>{PACKS.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>
          </label>
        </Setup>
      )}
      {game && !result && (
        <>
          {game.constraint ? (
            <section className="card" aria-label="Wheel">
              {open ? <FocusHeading key={spinId}>Pick {filled + 1}: {game.constraint.label}</FocusHeading> : <h2>Pick {filled + 1}: spin the wheel</h2>}
              {game.wheel && <PrizeWheel key={spinId} wedges={game.wheel.wedges} landed={game.wheel.landed} auto={auto} onLanded={() => setShown(spinId)} />}
              {open && <AnswerInput key={`${slot}-${filled}`} label={`Player for ${role(slot)}`} onSubmit={pick} busy={busy} search={search} min={3} />}
              <div className="row">
                <button type="button" className="btn ghost" onClick={respin} disabled={busy || !open || !game.respins}>Re-spin ({game.respins} left)</button>
                <button type="button" className="btn ghost" onClick={finish} disabled={busy}>Give up</button>
              </div>
            </section>
          ) : (
            <section className="card">
              <FocusHeading>All eight slots are filled</FocusHeading>
              <div><button type="button" className="btn" onClick={finish} disabled={busy}>Grade my draft</button></div>
            </section>
          )}
          <p role="status" className={`status ${note ? (note.ok ? "ok" : "bad") : ""}`}>{note?.text}</p>
          <fieldset>
            <legend>Lineup, {filled} of 8</legend>
            <div className="formation">
              {SLOTS.map((s) => (
                <label key={s} className={`slot ${s} ${slot === s && game.constraint ? "on" : ""} ${game.picks[s] ? "full" : ""}`}>
                  <input type="radio" name="slot" checked={slot === s} disabled={!!game.picks[s] || !game.constraint} onChange={() => { setSlot(s); setNote(null); }} />
                  <strong>{role(s)}</strong>
                  <span>{game.picks[s]?.name ?? "Empty"}</span>
                </label>
              ))}
            </div>
          </fieldset>
          <p className="muted small">{game.rules_text}</p>
        </>
      )}
      {result && (
        <section className="card over" aria-label="Draft result">
          <FocusHeading>Grade {result.grade}: {result.percent}% of the best lineup</FocusHeading>
          <p className="muted small">The best lineup takes one player from each of your spins, in the slots that add up highest.</p>
          <div className="row">
            <button type="button" className="btn" onClick={() => { setGame(null); setResult(null); setNote(null); }}>Play again</button>
          </div>
          <Table title="Your lineup" rows={result.lineup} />
          <Table title="Best possible lineup" rows={result.optimal} />
        </section>
      )}
    </>
  );
}
