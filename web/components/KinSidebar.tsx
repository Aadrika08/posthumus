import Link from "next/link";

import type { KinSummary } from "@/lib/corpus";

interface KinSidebarProps {
  subjectId: string;
  topKin: KinSummary[];
}

const COHORT_LABELS: Record<string, string> = {
  counters: "Counters",
  imaginers: "Imaginers",
  lonely: "Lonely",
  listeners: "Listeners",
};

export default function KinSidebar({ subjectId, topKin }: KinSidebarProps) {
  if (!topKin || topKin.length === 0) {
    return (
      <aside
        aria-label={`Kin sidebar for ${subjectId}`}
        style={{
          padding: 16,
          background: "#101010",
          border: "1px solid #2c2c2c",
          borderRadius: 4,
          color: "#888",
          fontFamily: "Georgia, serif",
          fontStyle: "italic",
        }}
      >
        <strong style={{ fontStyle: "normal" }}>Kin</strong>
        <p style={{ margin: "8px 0 0" }}>
          No neighbours cleared the 0.85 cosine threshold for this subject.
        </p>
      </aside>
    );
  }

  return (
    <aside
      aria-label={`Kin sidebar for ${subjectId}`}
      style={{
        padding: 16,
        background: "#101010",
        border: "1px solid #2c2c2c",
        borderRadius: 4,
      }}
    >
      <h3
        style={{
          margin: "0 0 8px",
          fontFamily: "Georgia, serif",
          fontSize: "1rem",
          color: "#bcb",
        }}
      >
        Kin (top {topKin.length})
      </h3>
      <ul
        style={{
          listStyle: "none",
          padding: 0,
          margin: 0,
          fontFamily: "monospace",
          fontSize: "0.9rem",
        }}
      >
        {topKin.map((kin) => (
          <li
            key={kin.corpus_id}
            style={{
              padding: "6px 0",
              borderBottom: "1px solid #222",
              display: "flex",
              justifyContent: "space-between",
              gap: 12,
            }}
          >
            <Link
              href={`/${kin.cohort}/${kin.subject_id}`}
              style={{ color: "#9fc" }}
            >
              {COHORT_LABELS[kin.cohort] ?? kin.cohort} · {kin.subject_id}
            </Link>
            <span style={{ color: "#888" }}>
              {(kin.similarity * 100).toFixed(1)}%
            </span>
          </li>
        ))}
      </ul>
    </aside>
  );
}
