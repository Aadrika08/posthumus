import Link from "next/link";

import Constellation from "@/components/Constellation";
import { loadCorpus } from "@/lib/corpus";

const COHORT_LABELS: Record<string, string> = {
  counters: "The Counters",
  imaginers: "The Imaginers",
  lonely: "The Lonely",
  listeners: "The Listeners",
};

const EMOTIONS = [
  "amusement",
  "inspiration",
  "joy",
  "tenderness",
  "anger",
  "fear",
  "disgust",
  "sadness",
  "neutral",
] as const;

export default function Home() {
  const corpus = loadCorpus();
  const cohorts = Array.from(
    new Set(corpus.subjects.map((subject) => subject.cohort)),
  ).sort();
  const presentEmotions = EMOTIONS.filter(
    (emotion) =>
      corpus.subjects.filter(
        (subject) => subject.prediction?.dominant_emotion === emotion,
      ).length > 0,
  );
  const lowConfidenceCount = corpus.subjects.filter(
    (subject) =>
      subject.prediction !== undefined &&
      subject.prediction.mean_confidence < 0.35,
  ).length;

  return (
    <main style={{ padding: "40px 24px", maxWidth: 1080, margin: "0 auto" }}>
      <h1 style={{ marginBottom: 8 }}>Letters to the Thousand</h1>
      <p style={{ color: "#9aa", maxWidth: 720, lineHeight: 1.6 }}>
        {corpus.subjects.length} anonymous participants. {corpus.edges.length}{" "}
        edges drawn between predicted-emotion distributions above a cosine
        similarity of 0.85. Click a star to read what the model thought it
        knew.
      </p>

      <nav
        aria-label="Cohort navigation"
        style={{
          display: "flex",
          gap: 16,
          margin: "16px 0 12px",
          flexWrap: "wrap",
        }}
      >
        {cohorts.map((cohort) => (
          <Link key={cohort} href={`/${cohort}`} style={{ color: "#9fc" }}>
            {COHORT_LABELS[cohort] ?? cohort} (
            {corpus.subjects.filter((s) => s.cohort === cohort).length})
          </Link>
        ))}
      </nav>
      <nav
        aria-label="Project navigation"
        style={{
          display: "flex",
          gap: 16,
          margin: "0 0 24px",
          flexWrap: "wrap",
          color: "#9aa",
          fontFamily: "monospace",
          fontSize: "0.85rem",
        }}
      >
        <Link href="/the-model" style={{ color: "#9fc" }}>
          /the-model
        </Link>
        <Link href="/about" style={{ color: "#9fc" }}>
          /about
        </Link>
        <Link href="/random" style={{ color: "#9fc" }}>
          /random — send me a stranger
        </Link>
        <Link href="/uncertain" style={{ color: "#9fc" }}>
          /uncertain ({lowConfidenceCount})
        </Link>
        {presentEmotions.map((emotion) => {
          const count = corpus.subjects.filter(
            (subject) => subject.prediction?.dominant_emotion === emotion,
          ).length;
          return (
            <Link
              key={emotion}
              href={`/emotions/${emotion}`}
              style={{ color: "#caa6ff" }}
            >
              /emotions/{emotion} ({count})
            </Link>
          );
        })}
      </nav>

      <Constellation corpus={corpus} />
    </main>
  );
}
