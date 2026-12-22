"use client";
import { useState } from "react";
import { api, BASE, type Clue } from "@/lib/api";
import type { Round } from "@/lib/useRound";
import AnswerInput from "./AnswerInput";
import { CreditLine, Photo } from "./Game";
import Icon from "./Icon";

/** The body of one round of any kind: what is shown, and how it is answered. Key it by challenge. */
export default function Challenge({ round: r, pass = "Give up" }: { round: Round; pass?: string }) {
  const c = r.challenge!;
  const open = !r.reveal;
  const [more, setMore] = useState<{ clues: Clue[]; total: number } | null>(null);
  const clues = more?.clues ?? c.clues;
  const last = !!clues && clues.length === (more?.total ?? c.clue_total);
  const ask = () => void r.act(async () => { if (!last) setMore(await api.clue(c.challenge_id)); });
  const photo = open && c.headshot_url && c.photo_credit
    ? <Photo src={BASE + c.headshot_url} alt="Photo of the mystery player" credit={c.photo_credit} />
    : null;

  const controls = open && (
    <>
      {clues && (
        <div className="row">
          {/* aria-disabled keeps keyboard focus on the button between clues */}
          <button type="button" className="btn" onClick={ask} aria-disabled={r.busy || last}>Next clue</button>
          {last && <p className="muted small">That was the last clue.</p>}
        </div>
      )}
      {c.options
        ? <div className="choices" role="group" aria-label="What connects them">
            {c.options.map((o) => <button key={o} type="button" className="btn ghost" disabled={r.busy} onClick={() => r.submit({ answer: o, label: o })}>{o}</button>)}
          </div>
        : c.choices
          ? <div className="choices" role="group" aria-label="Choose the player">
              {c.choices.map((n) => <button key={n} type="button" className="btn ghost" disabled={r.busy} onClick={() => r.submit({ answer: n, label: n })}>{n}</button>)}
            </div>
          : <AnswerInput onSubmit={r.submit} busy={r.busy} />}
      {!c.options && <p className="muted small">{c.attempts_left} {c.attempts_left === 1 ? "guess" : "guesses"} left</p>}
      <div><button type="button" className="btn ghost" onClick={r.giveUp} disabled={r.busy}>{pass}</button></div>
    </>
  );

  return (
    <>
      {c.players && (
        <ul className="faces">
          {c.players.map((p) => (
            <li key={p.name}>
              {p.headshot_url && p.author && p.license
                ? <figure style={{ margin: 0 }}>
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={p.headshot_url} alt="" referrerPolicy="no-referrer" />
                    <CreditLine credit={{ author: p.author, license: p.license }} page={r.reveal ? p.page_url : null} />
                  </figure>
                : <span className="noface"><Icon name="user" /></span>}
              <strong>{p.name}</strong>
            </li>
          ))}
        </ul>
      )}
      {clues && (
        <ol className="clues" aria-live="polite">
          {clues.map((k) => (
            <li key={k.kind}>
              <h3>{k.title}</h3>
              {k.lines.map((l) => <p key={l}>{l}</p>)}
              {k.image && k.credit && open && <Photo src={BASE + k.image} alt="Photo of the mystery player" credit={k.credit} />}
            </li>
          ))}
        </ol>
      )}
      {photo ? <div className="duo">{photo}<div className="stack">{controls}</div></div> : controls}
    </>
  );
}
