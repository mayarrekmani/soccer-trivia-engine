"use client";
import { useMeta } from "@/lib/useMeta";

export default function SiteFooter() {
  const meta = useMeta();
  return (
    <footer>
      <div className="wrap">
        <span>Unofficial fan project. Not affiliated with FIFA, UEFA, any league, club, national team, player or EA SPORTS.</span>
        {meta && <span>Data updated {new Date(meta.imported_at).toLocaleDateString("en-US", { dateStyle: "medium" })}</span>}
      </div>
    </footer>
  );
}
