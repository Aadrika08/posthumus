import Link from "next/link";

import SubjectRows from "@/components/SubjectRows";
import { UNCERTAIN_BELOW, corpusStats, loadCorpus } from "@/lib/corpus";

export const metadata = {
  title: "The ones it could barely read",
};

export default function UncertainPage() {
  const stats = corpusStats();
  const subjects = loadCorpus()
    .subjects.filter(
      (subject) => (subject.prediction?.mean_confidence ?? 1) < UNCERTAIN_BELOW,
    )
    .sort(
      (left, right) =>
        (left.prediction?.mean_confidence ?? 1) -
        (right.prediction?.mean_confidence ?? 1),
    );

  const share = Math.round((subjects.length / stats.subjects) * 100);

  return (
    <main className="shell" id="main">
      <section className="section--flush">
        <p className="tag">
          Mean confidence below {UNCERTAIN_BELOW} · {subjects.length} of{" "}
          {stats.subjects} participants
        </p>
        <h1 className="head head--coarse">The ones it could barely read</h1>
        <p className="lede">
          This is not an exception the archive tucks away. It is {share} per
          cent of everyone here. A model that is right about one guess in five
          spends most of its time in this list, and every letter downstream of
          it was written from a reading this thin.
        </p>
        <p className="lede">
          Ordered from the quietest guess upward. The rows fade because the
          confidence does.
        </p>
      </section>

      <section className="section">
        <SubjectRows note="cohort" subjects={subjects} />
      </section>

      <section className="section--tight">
        <p className="tag">
          <Link className="link" href="/">
            Return to the field
          </Link>
        </p>
      </section>
    </main>
  );
}
