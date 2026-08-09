import Link from "next/link";

import PortraitTile from "@/components/PortraitTile";
import SubjectRows from "@/components/SubjectRows";
import { loadCorpus } from "@/lib/corpus";
import { EMOTION_LABELS, EMOTIONS } from "@/lib/dither";

export function generateStaticParams() {
  return EMOTIONS.map((emotion) => ({ emotion }));
}

export default async function EmotionPage({
  params,
}: {
  params: Promise<{ emotion: string }>;
}) {
  const { emotion } = await params;
  const subjects = loadCorpus()
    .subjects.filter((subject) => subject.prediction?.dominant_emotion === emotion)
    .sort(
      (left, right) =>
        (right.prediction?.mean_confidence ?? 0) -
        (left.prediction?.mean_confidence ?? 0),
    );

  const label = EMOTION_LABELS[emotion] ?? emotion;
  const only = subjects.length === 1 ? subjects[0] : null;

  return (
    <main className="shell" id="main">
      <section className="section--flush">
        <p className="tag">Predicted emotion · not testimony</p>
        <h1 className="head head--sm">{label}</h1>
        <p className="lede">
          The classifier reached for this word most often for {subjects.length}{" "}
          participant{subjects.length === 1 ? "" : "s"}. The word belongs to the
          model. There is no evidence any of them felt it.
        </p>
      </section>

      {/* A category with one member is drawn as one member. The emptiness is
          the finding, not a gap to fill. */}
      {only ? (
        <section className="section solo" aria-label={`The single ${label} reading`}>
          <Link
            className="solo__mark"
            href={`/${only.cohort}/${only.subject_id}`}
          >
            <PortraitTile
              cell={9}
              cohort={only.cohort}
              confidence={only.prediction?.mean_confidence ?? 0}
              emotion={emotion}
              grid={16}
              title={`${only.subject_id}, the only ${label} reading in the corpus`}
            />
            <span>
              {only.subject_id} · {only.cohort} ·{" "}
              {(only.prediction?.mean_confidence ?? 0).toFixed(3)} confidence ·
              the only one
            </span>
          </Link>
        </section>
      ) : (
        <section className="section">
          <p className="tag">
            {subjects.length} readings · strongest first
          </p>
          <SubjectRows note="cohort" subjects={subjects} />
        </section>
      )}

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
