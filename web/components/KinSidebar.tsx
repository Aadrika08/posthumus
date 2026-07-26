import Link from "next/link";

import type { KinSummary } from "@/lib/corpus";

const COHORT_LABELS: Record<string, string> = {
  counters: "Counters",
  imaginers: "Imaginers",
  lonely: "Lonely",
  listeners: "Listeners",
};

export default function KinSidebar({
  subjectId,
  topKin,
}: {
  subjectId: string;
  topKin: KinSummary[];
}) {
  return (
    <section className="kin-panel" aria-label={`Kin sidebar for ${subjectId}`}>
      <p className="rule-label">Nearest algorithmic kin</p>
      {!topKin || topKin.length === 0 ? (
        <p className="kin-panel__empty">
          No neighbours cleared the 0.85 cosine threshold for this light.
        </p>
      ) : (
        <ol>
          {topKin.map((kin, index) => (
            <li key={kin.corpus_id}>
              <span className="kin-panel__index">
                {String(index + 1).padStart(2, "0")}
              </span>
              <Link href={`/${kin.cohort}/${kin.subject_id}`}>
                {COHORT_LABELS[kin.cohort] ?? kin.cohort}
                <strong>{kin.subject_id}</strong>
              </Link>
              <span className="kin-panel__score">
                {(kin.similarity * 100).toFixed(1)}%
              </span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
