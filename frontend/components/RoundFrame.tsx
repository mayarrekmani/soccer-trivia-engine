import type { PlayerDetail } from "@/lib/api";
import type { Round } from "@/lib/useRound";
import Challenge from "./Challenge";
import RewardSlot from "./arcade/RewardSlot";
import { ErrorPanel, FocusHeading, Photo, Scorebar, Setup } from "./Game";

const season = (y: number) => `${y}/${String((y + 1) % 100).padStart(2, "0")}`;

function Player({ player: p }: { player: PlayerDetail }) {
  return (
    <div className="duo">
      {p.headshot_url && p.photo && <Photo src={p.headshot_url} alt={p.name} credit={p.photo} page={p.photo.page_url} />}
      <div className="stack">
        <h3>{p.name}</h3>
        <dl className="facts">
          <dt>Position</dt><dd>{p.position}</dd>
          {p.nationality && <><dt>Nationality</dt><dd>{p.nationality}</dd></>}
          {p.birth_date && <><dt>Born</dt><dd>{p.birth_date.slice(0, 4)}</dd></>}
          {!!p.caps && <><dt>Senior caps</dt><dd>{p.caps}</dd></>}
          <dt>League games</dt><dd>{p.career.appearances}</dd>
          <dt>Goals</dt><dd>{p.career.goals}</dd>
          <dt>Assists</dt><dd>{p.career.assists}</dd>
        </dl>
        <table className="data">
          <caption>Seasons in the data</caption>
          <thead><tr><th scope="col">Season</th><th scope="col">Club</th><th scope="col" className="n">Games</th></tr></thead>
          <tbody>{p.teams.map((t) => <tr key={`${t.season}-${t.team_id}`}><td>{season(t.season)}</td><td>{t.team}</td><td className="n">{t.games}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}

/** Title, score, setup, the round itself and the reveal: the parts every single-answer mode shares.
 *  `top`, `setup` and `actions` replace the score, the start form and the buttons after a round. */
export default function RoundFrame({ round: r, title, intro = "", top, setup, actions, pass }: {
  round: Round; title: string; intro?: string; top?: React.ReactNode; setup?: React.ReactNode; actions?: React.ReactNode; pass?: string;
}) {
  const c = r.challenge;
  return (
    <>
      <h1>{title}</h1>
      {top === undefined ? <Scorebar stats={r.stats} /> : top}
      <ErrorPanel error={r.error} />
      {!c && (setup ?? <Setup intro={intro} level={r.level} onLevel={r.setLevel} onStart={r.start} busy={r.busy} />)}
      {c && !r.reveal?.player && (
        <article className="card" key={c.challenge_id}>
          <FocusHeading>{c.prompt}</FocusHeading>
          <p className="muted small">{c.difficulty[0].toUpperCase() + c.difficulty.slice(1)}. {c.rules_text}</p>
          <Challenge round={r} pass={pass} />
        </article>
      )}
      <p role="status" className={`status ${r.note ? (r.note.ok ? "ok" : "bad") : ""}`}>{r.note?.text}</p>
      {r.reveal && (
        <section className="card over" aria-label="Round over">
          <FocusHeading>Round over</FocusHeading>
          <RewardSlot id={c?.challenge_id} />
          {r.reveal.connection && <p>The connection: <strong>{r.reveal.connection}</strong></p>}
          {!!r.reveal.examples?.length && <p>Some who fit: <strong>{r.reveal.examples.join(", ")}</strong></p>}
          <div className="row">
            {actions ?? <>
              <button type="button" className="btn" data-next onClick={r.start} disabled={r.busy}>Next round</button>
              <button type="button" className="btn ghost" onClick={r.reset}>Change difficulty</button>
            </>}
          </div>
          {r.reveal.player && <Player player={r.reveal.player} />}
        </section>
      )}
    </>
  );
}
