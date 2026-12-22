"use client";
import RoundFrame from "@/components/RoundFrame";
import { useRound } from "@/lib/useRound";

export default function Connections() {
  const r = useRound("connections", "/connections/start");
  return <RoundFrame round={r} title="Connections" intro="Four players share one thing. Pick it from four choices. You get one guess." />;
}
