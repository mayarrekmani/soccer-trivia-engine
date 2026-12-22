"use client";
import { useLevel } from "@/lib/useLevel";

/** Your level for every mode; saved on the server when you pick it. */
export default function DifficultyPicker() {
  const [level, setLevel] = useLevel();
  return (
    <fieldset>
      <legend>Your difficulty</legend>
      <div className="radios">
        {(["easy", "medium", "hard"] as const).map((d) => (
          <label key={d}><input type="radio" name="my-level" checked={level === d} onChange={() => setLevel(d)} />{d[0].toUpperCase() + d.slice(1)}</label>
        ))}
      </div>
    </fieldset>
  );
}
