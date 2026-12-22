import Link from "next/link";
import { modes } from "@/lib/modes";

export default function Home() {
  return (
    <>
      <div className="pitch">
        <h1>Soccer Trivia Engine</h1>
        <p>Covers the top five leagues of England, Spain, Germany, Italy and France: appearances from 2012/13, data to mid 2026.</p>
      </div>
      <ul className="modes">
        {modes.map((m) => (
          <li key={m.href}><Link href={m.href}><h2>{m.title}</h2><span>{m.text}</span></Link></li>
        ))}
      </ul>
    </>
  );
}
