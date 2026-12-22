"use client";
import { useEffect, useState } from "react";
import DifficultyPicker from "@/components/DifficultyPicker";
import Avatar, { PARTS } from "@/components/avatar/Avatar";
import XpBar from "@/components/arcade/XpBar";
import { ErrorPanel } from "@/components/Game";
import { api, ApiError, type AvatarState, type Progress, type Team, type Trophy } from "@/lib/api";
import { useArcade } from "@/lib/arcade";

export default function Profile() {
  const live = useArcade().progress;
  const [first, setFirst] = useState<Progress | null>(null);
  const p = live ?? first;
  const [data, setData] = useState<AvatarState | null>(null);
  const [look, setLook] = useState<AvatarState["avatar"] | null>(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState<ApiError | null>(null);
  const [teams, setTeams] = useState<Team[]>([]);
  const [trophies, setTrophies] = useState<Trophy[]>([]);
  // both before anything shows: a card filling in late would push the rest of the page down
  const load = () => Promise.all([api.avatar(), api.progress()]).then(([d, mine]) => { setData(d); setLook(d.avatar); setFirst(mine); setError(null); }, (e: ApiError) => setError(e));
  useEffect(() => {
    void load();
    api.teams().then((t) => setTeams([...t].sort((a, b) => a.name.localeCompare(b.name))), () => {});
    api.trophies().then(setTrophies, () => {});
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setNote(""); setError(null);
    try { const d = await api.saveAvatar(look!); setData(d); setLook(d.avatar); setNote("Saved."); window.dispatchEvent(new CustomEvent("look", { detail: d.avatar })); }
    catch (x) { setError(x as ApiError); }
  };
  if (!data || !look || !p) return <><h1>Profile</h1>{error ? <ErrorPanel error={error} onRetry={load} /> : <p className="muted">Loading</p>}</>;

  return (
    <>
      <h1>{data.avatar.nickname || "Profile"}</h1>
      <section className="card who" aria-label="Your player">
        <Avatar look={look} size={200} label="Your player" />
        <div className="stack">
          <h2>Level {p.level}, {p.title}</h2>
          <XpBar p={p} />
          {p.next_unlock && <p className="small">Next new part at level {p.next_unlock}.</p>}
          <dl className="stats">
            <div><dt>Rounds</dt><dd>{p.rounds}</dd></div>
            <div><dt>Correct</dt><dd>{p.correct}</dd></div>
            <div><dt>Best run</dt><dd>{p.best_streak}</dd></div>
            <div><dt>Jersey number</dt><dd>#{data.avatar.number}</dd></div>
          </dl>
          <p>Favorite club: <strong>{data.favorite_team ?? "None"}</strong></p>
        </div>
      </section>
      <section className="card"><DifficultyPicker /></section>
      <form className="card" onSubmit={save}>
        <h2>Edit profile</h2>
        <div className="field"><label htmlFor="team">Favorite club</label>
          <select id="team" value={String(look.team ?? "")} onChange={(e) => setLook({ ...look, team: e.target.value })}>
            <option value="">None</option>
            {teams.map((t) => <option key={t.team_id} value={t.team_id}>{t.name}</option>)}
          </select></div>
        <div className="field"><label htmlFor="num">Jersey number</label>
          <input id="num" type="text" inputMode="numeric" autoComplete="off" maxLength={2} required pattern="00|[1-9]?[0-9]" title="00, or 0 to 99" value={String(look.number)} onChange={(e) => setLook({ ...look, number: e.target.value })} /></div>
        {PARTS.map(([key, title, names]) => (
          <fieldset key={key}>
            <legend>{title}</legend>
            <div className="radios">
              {names.map((name, i) => {
                const need = data.locks[key]?.[i] ?? null, open = need !== null && need <= data.level;
                return (
                  <label key={name} className={open ? undefined : "muted"}>
                    <input type="radio" name={key} disabled={!open} checked={look[key] === i} onChange={() => setLook({ ...look, [key]: i })} />
                    {name}{!open && (need === null ? " (achievement)" : ` (level ${need})`)}
                  </label>
                );
              })}
            </div>
          </fieldset>
        ))}
        <div className="field"><label htmlFor="nick">Nickname</label>
          <input id="nick" type="text" maxLength={20} value={String(look.nickname ?? "")} onChange={(e) => setLook({ ...look, nickname: e.target.value })} /></div>
        <ErrorPanel error={error} />
        <div><button type="submit" className="btn">Save</button></div>
        <p role="status" className="status ok">{note}</p>
      </form>
      {trophies.length > 0 && (
        <section className="card" aria-labelledby="trophy-h">
          <h2 id="trophy-h">Trophy case: {trophies.filter((t) => t.earned).length} of {trophies.length}</h2>
          <ul className="trophies">
            {trophies.map((t, i) => (
              <li key={i} className={t.earned ? "got" : undefined}>
                <strong>{t.title}</strong>
                <span className="small">{t.text}</span>
                <span className="small muted">{t.earned ? "Earned" : "Locked"}{t.rarity != null && `, ${t.rarity}% of players have it`}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
