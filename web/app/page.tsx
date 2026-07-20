import Link from "next/link";

import Constellation from "@/components/Constellation";
import { loadCorpus } from "@/lib/corpus";

const COHORT_LABELS: Record<string, string> = {
  counters: "The Counters",
  imaginers: "The Imaginers",
  lonely: "The Lonely",
  listeners: "The Listeners",
};

export default function Home() {
  const corpus = loadCorpus();
  const cohorts = Array.from(
    new Set(corpus.subjects.map((subject) => subject.cohort)),
  ).sort();

  return (
    <main style={{ padding: "40px 24px", maxWidth: 1080, margin: "0 auto" }}>
      <h1 style={{ marginBottom: 8 }}>Letters to the Thousand</h1>
      <p style={{ color: "#9aa", maxWidth: 720, lineHeight: 1.6 }}>
        {corpus.subjects.length} anonymous participants. {corpus.edges.length}{" "}
        edges drawn between predicted-emotion distributions above a cosine
        similarity of 0.85. Click a star to read what the model thought it
        knew.
      </p>

      <nav style={{ display: "flex", gap: 16, margin: "16px 0 24px", flexWrap: "wrap" }}>
        {cohorts.map((cohort) => (
          <Link key={cohort} href={`/${cohort}`} style={{ color: "#9fc" }}>
            {COHORT_LABELS[cohort] ?? cohort} (
            {corpus.subjects.filter((s) => s.cohort === cohort).length})
          </Link>
        ))}
        <Link href="/the-model" style={{ color: "#9fc" }}>
          /the-model
        </Link>
      </nav>

      <Constellation corpus={corpus} />
    </main>
  );
}
