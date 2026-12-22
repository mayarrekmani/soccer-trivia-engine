"use client";
import { useEffect, useRef, useState } from "react";
import { api, type Level } from "./api";

const LEVEL_EVENT = "level";

/** A difficulty choice: starts at `fallback`, becomes the player's remembered level once known, unless they already chose. */
export function useLevel(fallback: Level = "medium"): [Level, (d: Level) => void] {
  const [v, setV] = useState(fallback);
  const touched = useRef(false);
  useEffect(() => { void api.level().then((d) => { if (d && !touched.current) setV(d); }); }, []);
  useEffect(() => {
    const hear = (e: Event) => { touched.current = true; setV((e as CustomEvent<Level>).detail); };
    window.addEventListener(LEVEL_EVENT, hear);
    return () => window.removeEventListener(LEVEL_EVENT, hear);
  }, []);
  // one setting: every selector on the page follows, and the server remembers it
  return [v, (d) => {
    window.dispatchEvent(new CustomEvent(LEVEL_EVENT, { detail: d }));
    api.setDifficulty(d).catch(() => {});
  }];
}
