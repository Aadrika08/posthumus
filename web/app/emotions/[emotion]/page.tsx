import Link from "next/link";

import { loadCorpus } from "@/lib/corpus";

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
];

export function generateStaticParams() {
  return EMOTIONS.map((emotion) => ({ emotion }));
}

export default async function EmotionPage({
  params,
}: {
  params: Promise<{ emotion: string }>;
}) {
  const { emotion } = await params;
  const corpus = loadCorpus();
  const matching = corpus.subjects
    .filter((subject) => subject.prediction?.dominant_emotion === emotion)
    .sort((left, right) => left.subject_id.localeCompare(right.subject_id));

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
        emotion / {emotion}
      </p>
      <h1 style={{ marginTop: 0, color: "#9fc" }}>{emotion}</h1>
      <p style={{ color: "#bcb", lineHeight: 1.6 }}>
        {matching.length === 0
          ? `No participant's dominant predicted emotion was ${emotion}.`
          : `${matching.length} participant${matching.length === 1 ? "" : "s"} whose dominant predicted emotion was ${emotion}.`}
      </p>

      {matching.length > 0 && (
        <ul
          style={{
            listStyle: "none",
            padding: 0,
            columnCount: 2,
            columnGap: 24,
            marginTop: 24,
          }}
        >
          {matching.map((subject) => (
            <li
              key={subject.subject_id}
              style={{
                breakInside: "avoid",
                padding: "4px 0",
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
                  color: "#888",
                  marginLeft: 8,
                  fontSize: "0.85rem",
                  fontFamily: "monospace",
                }}
              >
                {(
                  (subject.prediction?.mean_confidence ?? 0) * 100
                ).toFixed(1)}%
              </span>
            </li>
          ))}
        </ul>
      )}

      <nav style={{ marginTop: 32, fontFamily: "monospace", fontSize: "0.85rem" }}>
        <Link href="/" style={{ color: "#9fc" }}>
          ← back to the constellation
        </Link>
      </nav>
    </main>
  );
}