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
  const matching = loadCorpus()
    .subjects.filter(
      (subject) => subject.prediction?.dominant_emotion === emotion,
    )
    .sort((left, right) => left.subject_id.localeCompare(right.subject_id));

  return (
    <main className="prose-shell index-page" id="main">
      <header className="prose-hero">
        <p className="eyebrow">Predicted emotion / not testimony</p>
        <h1 className="page-title">{emotion}</h1>
        <p className="lede">
          The model used this word most often for {matching.length}{" "}
          participant{matching.length === 1 ? "" : "s"}. The name belongs to the
          classifier, not necessarily to them.
        </p>
      </header>
      <ul className="archive-list">
        {matching.map((subject) => (
          <li className="archive-list__item" key={subject.corpus_id}>
            <Link href={`/${subject.cohort}/${subject.subject_id}`}>
              {subject.cohort} / {subject.subject_id}
            </Link>
            <span className="archive-list__meta">
              {((subject.prediction?.mean_confidence ?? 0) * 100).toFixed(1)}%
              confidence
            </span>
          </li>
        ))}
      </ul>
      <p className="index-page__return">
        <Link className="text-link" href="/">
          ← Return to the constellation
        </Link>
      </p>
    </main>
  );
}
