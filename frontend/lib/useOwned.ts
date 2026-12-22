"use client";
import { useEffect, useState } from "react";
import { api } from "./api";

let cache: Promise<Set<string>> | null = null;
/** Call after the player's cards change, so the badges catch up. */
export const forgetOwned = () => { cache = null; };
if (typeof window !== "undefined") window.addEventListener("account", forgetOwned);
const NONE = new Set<string>();

/** Players the person holds a card of, fetched once there are suggestions to mark. */
export function useOwned(wanted: boolean): Set<string> {
  const [owned, setOwned] = useState(NONE);
  useEffect(() => {
    if (!wanted) return;
    cache ??= api.owned().then((ids) => new Set(ids), () => { cache = null; return NONE; });
    void cache.then(setOwned);
  }, [wanted]);
  return owned;
}
