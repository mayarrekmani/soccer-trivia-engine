"use client";
// Progress and the newest reward: the one piece of shared state, fed by events from api.ts.
import { useSyncExternalStore } from "react";
import { api, type Progress, type Reward, type Shop } from "./api";
import { cue } from "./sound";

export type Paid = Reward & { challenge_id: string };
interface State { progress: Progress | null; reward: Paid | null; shop: Shop | null }

const EMPTY: State = { progress: null, reward: null, shop: null };
let state = EMPTY;
let started = false;
const subs = new Set<() => void>();
const set = (x: Partial<State>) => { state = { ...state, ...x }; subs.forEach((f) => f()); };

async function load() {
  try { set({ progress: await api.progress() }); }
  catch (e) { if ((e as { status?: number }).status !== 404) setTimeout(() => void load(), 5000); } // the free server may still be waking up
}
/** Coins and waiting packs, shared by the strip, the hub and the Packs page. */
export const refreshShop = () => api.shop().then((shop) => { set({ shop }); return shop; });
function start() {
  started = true;
  window.addEventListener("reward", (e) => {
    const reward = (e as CustomEvent<Paid>).detail;
    set({ reward, progress: reward.progress });
    if (state.shop && reward.coins_total != null) set({ shop: { ...state.shop, coins: reward.coins_total, left: reward.coins_left ?? state.shop.left } });
    if (reward.level_up) cue("levelup");
  });
  window.addEventListener("look", (e) => {
    if (state.progress) set({ progress: { ...state.progress, avatar: (e as CustomEvent<Progress["avatar"]>).detail } });
  });
  window.addEventListener("account", () => { set(EMPTY); void load(); refreshShop().catch(() => {}); });
  void load();
  refreshShop().catch(() => {}); // the Packs page shows its own error
}
const subscribe = (f: () => void) => {
  if (!started) start();
  subs.add(f);
  return () => void subs.delete(f);
};
export const useArcade = () => useSyncExternalStore(subscribe, () => state, () => EMPTY);
