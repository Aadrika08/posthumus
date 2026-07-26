import Link from "next/link";

import { loadCorpus } from "@/lib/corpus";

const THRESHOLD = 0.35;

export default function UncertainPage() {
  const matching = loadCorpus()
    .subjects.filter(
      (subject) =>
        subject.prediction !== undefined &&
        subject.prediction.mean_confidence < THRESHOLD,
    )
    .sort(
      (left, right) =>
        (left.prediction?.mean_confidence ?? 1) -
        (right.prediction?.mean_confidence ?? 1),
    );

  return (
    <main className="prose-shell index-page" id="main">
      <header className="prose-hero">
        <p className="eyebrow">Uncertain / confidence below 35%</p>
        <h1 className="page-title">The ones it couldn&apos;t read</h1>
        <p className="lede">
          {matching.length} people at the edge of the classifier&apos;s
          certainty, ordered from its quietest guess upward.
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
