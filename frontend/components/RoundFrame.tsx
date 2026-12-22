import type { PlayerDetail } from "@/lib/api";
import type { Round } from "@/lib/useRound";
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

/** Title, score, setup, the round itself and the reveal: the parts every single-answer mode shares. */
export default function RoundFrame({ round: r, title, intro, children }: { round: Round; title: string; intro: string; children: React.ReactNode }) {
  const c = r.challenge;
  return (
    <>
      <h1>{title}</h1>
      <Scorebar stats={r.stats} />
      <ErrorPanel error={r.error} />
      {!c && <Setup intro={intro} level={r.level} onLevel={r.setLevel} onStart={r.start} busy={r.busy} />}
      {c && !r.reveal?.player && (
        <article className="card" key={c.challenge_id}>
          <FocusHeading>{c.prompt}</FocusHeading>
          <p className="muted small">{c.difficulty[0].toUpperCase() + c.difficulty.slice(1)}. {c.rules_text}</p>
          {children}
        </article>
      )}
      <p role="status" className={`status ${r.note ? (r.note.ok ? "ok" : "bad") : ""}`}>{r.note?.text}</p>
      {r.reveal && (
        <section className="card over" aria-label="Round over">
          <FocusHeading>Round over</FocusHeading>
          {r.reveal.connection && <p>The connection: <strong>{r.reveal.connection}</strong></p>}
          <div className="row">
            <button type="button" className="btn" onClick={r.start} disabled={r.busy}>Next round</button>
            <button type="button" className="btn ghost" onClick={r.reset}>Change difficulty</button>
          </div>
          {r.reveal.player && <Player player={r.reveal.player} />}
        </section>
      )}
    </>
  );
}
