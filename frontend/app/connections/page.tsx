"use client";
import { CreditLine } from "@/components/Game";
import Icon from "@/components/Icon";
import RoundFrame from "@/components/RoundFrame";
import { useRound } from "@/lib/useRound";

export default function Connections() {
  const r = useRound("connections", "/connections/start");
  const c = r.challenge;
  return (
    <RoundFrame round={r} title="Connections" intro="Four players share one thing. Pick it from four choices. You get one guess.">
      {c && (
        <ul className="faces">
          {c.players?.map((p) => (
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
      {c && !r.reveal && (
        <>
          <div className="choices" role="group" aria-label="What connects them">
            {c.options?.map((o) => <button key={o} type="button" className="btn ghost" disabled={r.busy} onClick={() => r.submit({ answer: o, label: o })}>{o}</button>)}
          </div>
          <div><button type="button" className="btn ghost" onClick={r.giveUp} disabled={r.busy}>Give up</button></div>
        </>
      )}
    </RoundFrame>
  );
}
