import Link from "next/link";

import { loadCorpus } from "@/lib/corpus";

const COHORT_LABELS: Record<string, string> = {
  counters: "The Counters",
  imaginers: "The Imaginers",
  lonely: "The Lonely",
  listeners: "The Listeners",
};

const COHORT_INTROS: Record<string, string> = {
  counters:
    "Two minutes of mental arithmetic. The model watches numbers become signals, then mistakes the signal for an interior life.",
  imaginers:
    "Movement performed, movement imagined. A collection of gestures that happened only in the nervous system.",
  lonely:
    "A roving auditory experiment with social and non-social tones. Loneliness belongs to the study context—not to any letter we may invent.",
  listeners:
    "Music entered the room. The classifier divided its residue into nine emotional names.",
};

export function generateStaticParams() {
  return Array.from(
    new Set(loadCorpus().subjects.map((subject) => subject.cohort)),
  ).map((cohort) => ({ cohort }));
}

export default async function CohortPage({
  params,
}: {
  params: Promise<{ cohort: string }>;
}) {
  const { cohort } = await params;
  const subjectList = loadCorpus()
    .subjects.filter((subject) => subject.cohort === cohort)
    .sort((left, right) => left.subject_id.localeCompare(right.subject_id));
  const citation = subjectList[0]?.citation;

  return (
    <main className={`cohort-page page-shell cohort-page--${cohort}`} id="main">
      <header className="cohort-hero">
        <div>
          <p className="eyebrow">Cohort / {cohort}</p>
          <h1 className="page-title">
            {COHORT_LABELS[cohort] ?? cohort}
          </h1>
        </div>
        <div className="cohort-hero__note">
          <span>{subjectList.length}</span>
          <p>{COHORT_INTROS[cohort] ?? ""}</p>
        </div>
      </header>

      {citation && (
        <aside className="citation-strip" aria-label="Dataset citation">
          <span>Source record</span>
          <p>
            {citation.pi}, {citation.institution}. {citation.publication}.
          </p>
          <Link
            href={citation.dataset_url}
            rel="noopener noreferrer"
            target="_blank"
          >
            Dataset &amp; license ↗
          </Link>
        </aside>
      )}

      <section className="cohort-archive" aria-labelledby="participants-title">
        <p className="rule-label" id="participants-title">
          {subjectList.length} anonymous records
        </p>
        <ol>
          {subjectList.map((subject, index) => (
            <li key={subject.subject_id}>
              <span>{String(index + 1).padStart(3, "0")}</span>
              <Link href={`/${cohort}/${subject.subject_id}`}>
                {subject.subject_id}
              </Link>
              <span>{subject.prediction?.dominant_emotion ?? "unread"}</span>
              <span>
                {((subject.prediction?.mean_confidence ?? 0) * 100).toFixed(1)}%
              </span>
              <span aria-hidden="true">↗</span>
            </li>
          ))}
        </ol>
      </section>

      <Link className="text-link" href="/">
        ← Return to the whole field
      </Link>
    </main>
  );
}
