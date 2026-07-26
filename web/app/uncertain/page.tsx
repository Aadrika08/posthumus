import Link from "next/link";

import { loadCorpus } from "@/lib/corpus";

const LOW_CONFIDENCE_THRESHOLD = 0.35;

export function generateStaticParams() {
  return [{}];
}

export default function UncertainPage() {
  const corpus = loadCorpus();
  const matching = corpus.subjects
    .filter(
      (subject) =>
        subject.prediction !== undefined &&
        subject.prediction.mean_confidence < LOW_CONFIDENCE_THRESHOLD,
    )
    .sort(
      (left, right) =>
        (left.prediction?.mean_confidence ?? 1) -
        (right.prediction?.mean_confidence ?? 1),
    );

  return (
    <main
      style={{
        padding: "40px 24px",
        maxWidth: 720,
        margin: "0 auto",
        fontFamily: "Georgia, serif",
      }}
    >
      <p
        style={{
          color: "#9aa",
          fontFamily: "monospace",
          marginBottom: 4,
        }}
      >
        uncertain / mean confidence below {LOW_CONFIDENCE_THRESHOLD.toFixed(2)}
      </p>
      <h1 style={{ marginTop: 0 }}>The ones the model couldn&apos;t read</h1>
      <p style={{ color: "#bcb", lineHeight: 1.6 }}>
        {matching.length} participant{matching.length === 1 ? "" : "s"} whose
        mean confidence fell below the {LOW_CONFIDENCE_THRESHOLD.toFixed(2)}{" "}
        threshold — the algorithm&apos;s silences, sorted from least confident
        upward.
      </p>

      {matching.length > 0 ? (
        <ul
          style={{
            listStyle: "none",
            padding: 0,
            marginTop: 24,
          }}
        >
          {matching.map((subject) => (
            <li
              key={subject.corpus_id}
              style={{
                padding: "8px 0",
                borderBottom: "1px solid #222",
                display: "flex",
                justifyContent: "space-between",
                gap: 12,
              }}
            >
              <Link
                href={`/${subject.cohort}/${subject.subject_id}`}
                style={{ color: "#9fc" }}
              >
                {subject.cohort}/{subject.subject_id}
              </Link>
              <span
                style={{
                  color: "#caa6ff",
                  fontFamily: "monospace",
                  fontSize: "0.85rem",
                }}
              >
                {((subject.prediction?.mean_confidence ?? 0) * 100).toFixed(1)}%
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <p style={{ color: "#888" }}>No subjects in this category.</p>
      )}

      <nav style={{ marginTop: 32, fontFamily: "monospace", fontSize: "0.85rem" }}>
        <Link href="/" style={{ color: "#9fc" }}>
          ← back to the constellation
        </Link>
      </nav>
    </main>
  );
}
