import Link from "next/link";

import type { KinSummary } from "@/lib/corpus";

export default function KinSidebar({
  subjectId,
  topKin,
}: {
  subjectId: string;
  topKin: KinSummary[];
}) {
  return (
    <section className="panel" aria-label="Nearest kin">
      <p className="panel__title">Nearest by cosine</p>
      {topKin.length === 0 ? (
        <p>
          No other participant came within the 0.85 cosine threshold of{" "}
          {subjectId}. The model found nothing to file them beside.
        </p>
      ) : (
        <>
          <ul className="kin">
            {topKin.map((kin, index) => (
              <li key={kin.corpus_id}>
                <Link href={`/${kin.cohort}/${kin.subject_id}`}>
                  <em>{String(index + 1).padStart(2, "0")}</em>
                  {kin.subject_id}
                  <span>{kin.similarity.toFixed(3)}</span>
                </Link>
              </li>
            ))}
          </ul>
          <p>
            Proximity between two probability distributions, not between two
            people. It says the classifier was confused in a similar way twice.
          </p>
        </>
      )}
    </section>
  );
}
