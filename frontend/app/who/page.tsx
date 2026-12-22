"use client";
import RoundFrame from "@/components/RoundFrame";
import { useRound } from "@/lib/useRound";

export default function Who() {
  const r = useRound("player_identification", "/game/generate");
  return <RoundFrame round={r} title="Who's That Player?" intro="Name the player in the photo. Easy gives you four names to choose from." />;
}
