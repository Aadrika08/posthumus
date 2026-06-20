import Link from "next/link";
import { loadCorpus } from "@/lib/corpus";

export default function Home() {
  const { subjects } = loadCorpus();
  return (
    <main style={{ padding: 40 }}>
      <h1>The Constellation (skeleton)</h1>
      <ul>
        {subjects.map((s) => (
          <li key={s.subject_id}>
            <Link href={`/${s.cohort}/${s.subject_id}`} style={{ color: "#9fc" }}>
              {s.subject_id} · {s.cohort} · {s.prediction?.dominant_emotion ?? "—"}
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
