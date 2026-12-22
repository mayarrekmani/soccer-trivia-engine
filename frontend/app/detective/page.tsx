"use client";
import RoundFrame from "@/components/RoundFrame";
import { useRound } from "@/lib/useRound";

export default function Detective() {
  const r = useRound("career_detective", "/detective/start");
  return <RoundFrame round={r} title="Career Detective" intro="One hidden player. Ask for clues one at a time and guess whenever you like. Fewer clues score more." />;
}
