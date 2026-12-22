"use client";
import { useEffect, useId, useRef, useState } from "react";
import { api, type Answer, type Hit } from "@/lib/api";
import { useOwned } from "@/lib/useOwned";

/** Accessible combobox (ARIA 1.2 list autocomplete). Enter submits the highlighted player, or the typed text. */
export default function AnswerInput({ onSubmit, busy, label = "Your answer", search = api.search, min = 2 }: {
  onSubmit: (a: Answer) => void; busy?: boolean; label?: string; search?: (q: string, signal: AbortSignal) => Promise<Hit[]>; min?: number;
}) {
  const id = useId();
  const [text, setText] = useState("");
  const [hits, setHits] = useState<Hit[]>([]);
  const [note, setNote] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const abort = useRef<AbortController>(undefined);
  const owned = useOwned(hits.length > 0);
  const stop = () => { clearTimeout(timer.current); abort.current?.abort(); };
  useEffect(() => stop, []);

  const change = (v: string) => {
    setText(v); setActive(-1); setOpen(true); stop();
    if (v.trim().length < min) { setHits([]); setNote(""); return; }
    timer.current = setTimeout(() => {
      const ctl = (abort.current = new AbortController());
      search(v.trim(), ctl.signal).then(
        (h) => { setHits(h); setNote(h.length ? "" : "No players match. You can still submit the name."); },
        () => { if (!ctl.signal.aborted) { setHits([]); setNote("Suggestions are unavailable. You can still submit the name."); } },
      );
    }, 200);
  };
  const send = (a: Answer) => { if (busy) return; stop(); setText(""); setHits([]); setNote(""); setOpen(false); setActive(-1); onSubmit(a); };
  const pick = (h: Hit) => send({ player_id: h.player_id, label: h.name });
  const submit = () => {
    const h = hits[active];
    if (open && h) pick(h);
    else if (text.trim()) send({ answer: text.trim(), label: text.trim() });
  };
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setOpen(true); setActive((a) => Math.min(a + 1, hits.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, -1)); }
    else if (e.key === "Escape") setOpen(false);
    else if (e.key === "Enter") { e.preventDefault(); submit(); }
  };
  const show = open && hits.length > 0;

  return (
    <div className="combo">
      <label htmlFor={`${id}-in`}>{label}</label>
      <div className="row">
        <div style={{ flex: 1, minWidth: 0 }}>
          <input id={`${id}-in`} type="text" role="combobox" aria-expanded={show} aria-controls={`${id}-list`} aria-autocomplete="list"
            aria-activedescendant={show && active >= 0 ? `${id}-o${active}` : undefined} autoComplete="off" spellCheck={false} enterKeyHint="send"
            value={text} onChange={(e) => change(e.target.value)} onKeyDown={onKey} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} />
          <ul id={`${id}-list`} role="listbox" aria-label="Matching players" hidden={!show}>
            {hits.map((h, i) => (
              <li key={h.player_id} id={`${id}-o${i}`} role="option" aria-selected={i === active} onMouseDown={(e) => { e.preventDefault(); pick(h); }}>
                <span>{h.name}{owned.has(h.player_id) && <span className="has-card small">Card</span>}</span><span className="small">{h.position}, {h.first_season}-{h.last_season + 1}</span>
              </li>
            ))}
          </ul>
        </div>
        <button type="button" className="btn" disabled={busy || !text.trim()} onClick={submit}>Submit</button>
      </div>
      <p className="muted small" role="status">{note}</p>
    </div>
  );
}
