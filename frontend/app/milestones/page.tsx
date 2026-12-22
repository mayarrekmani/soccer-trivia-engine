"use client";
import RoundFrame from "@/components/RoundFrame";
import { useRound } from "@/lib/useRound";

export default function Milestones() {
  const r = useRound("milestone", "/milestones/start");
  return <RoundFrame round={r} title="Milestones" intro="Name a player who reached a number of league goals in one season. Any player who did counts. You get three guesses." />;
}
