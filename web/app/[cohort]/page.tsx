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
    "36 participants from PhysioNet eegmat 1.0.0; two 60-second recordings per subject during timed mental arithmetic.",
  imaginers:
    "109 participants from PhysioNet eegmmidb 1.0.0; up to 14 recordings per subject across baseline, executed, and imagined fist movements.",
  lonely:
    "99 participants from OpenNeuro ds007827; roving auditory oddball with social and non-social complex tones.",
  listeners:
    "21 unique subject IDs across the OpenNeuro ds002722 family (BCMI-MIdAS affective music series); multiple runs each.",
};

export function generateStaticParams() {
  const cohorts = new Set<string>();
  for (const subject of loadCorpus().subjects) {
    cohorts.add(subject.cohort);
  }
  return Array.from(cohorts).map((cohort) => ({ cohort }));
}

export default async function CohortPage({
  params,
}: {
  params: Promise<{ cohort: string }>;
}) {
  const { cohort } = await params;
  const corpus = loadCorpus();
  const subjectList = corpus.subjects
    .filter((subject) => subject.cohort === cohort)
    .sort((left, right) => left.subject_id.localeCompare(right.subject_id));
  const citation = subjectList[0]?.citation;
  const label = COHORT_LABELS[cohort] ?? cohort;
  const intro = COHORT_INTROS[cohort] ?? "";

  return (
    <main style={{ padding: "40px 24px", maxWidth: 720, margin: "0 auto" }}>
      <p style={{ color: "#9aa", fontFamily: "monospace", marginBottom: 4 }}>
        cohort / {cohort}
      </p>
      <h1 style={{ marginTop: 0 }}>{label}</h1>
      <p style={{ color: "#bcb", lineHeight: 1.6 }}>{intro}</p>
      {citation && (
        <p
          style={{
            color: "#888",
            fontSize: "0.85rem",
            lineHeight: 1.5,
            borderLeft: "2px solid #444",
            paddingLeft: 12,
            margin: "16px 0",
          }}
        >
          {citation.pi}, {citation.institution}. {citation.publication}.<br />
          <Link
            href={citation.dataset_url}
            style={{ color: "#9fc" }}
            rel="noopener noreferrer"
            target="_blank"
          >
            {citation.dataset_url}
          </Link>{" "}
          — {citation.license}
          {citation.redistribution_note && (
            <>
              <br />
              {citation.redistribution_note}
            </>
          )}
        </p>
      )}

      <h2 style={{ marginTop: 32 }}>{subjectList.length} participants</h2>
      <ul style={{ listStyle: "none", padding: 0, columnCount: 2, columnGap: 24 }}>
        {subjectList.map((subject) => (
          <li key={subject.subject_id} style={{ breakInside: "avoid", padding: "4px 0" }}>
            <Link
              href={`/${cohort}/${subject.subject_id}`}
              style={{ color: "#9fc" }}
            >
              {subject.subject_id}
            </Link>
            <span style={{ color: "#888", marginLeft: 8, fontSize: "0.85rem" }}>
              {subject.prediction?.dominant_emotion ?? "—"}
            </span>
          </li>
        ))}
      </ul>
    </main>
  );
}
