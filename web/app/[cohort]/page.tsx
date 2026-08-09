import Link from "next/link";

import PortraitTile from "@/components/PortraitTile";
import SubjectRows from "@/components/SubjectRows";
import { loadCorpus } from "@/lib/corpus";
import { COHORT_LABELS, COHORT_TEXTURES } from "@/lib/dither";

const COHORT_INTROS: Record<string, string> = {
  counters:
    "Two minutes of mental arithmetic. The model watches numbers become signals, then mistakes the signal for an interior life.",
  imaginers:
    "Movement performed, movement imagined. A collection of gestures that happened only in the nervous system.",
  lonely:
    "A roving auditory experiment with social and non-social tones. Loneliness belongs to the study context — not to any letter we may invent.",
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
  const subjects = loadCorpus()
    .subjects.filter((subject) => subject.cohort === cohort)
    .sort((left, right) => left.subject_id.localeCompare(right.subject_id));
  const citation = subjects[0]?.citation;
  const mean =
    subjects.reduce(
      (sum, subject) => sum + (subject.prediction?.mean_confidence ?? 0),
      0,
    ) / Math.max(1, subjects.length);

  return (
    <main className="shell" id="main">
      <section className="section--flush">
        <p className="tag">
          Cohort · {cohort} · {COHORT_TEXTURES[cohort] ?? "scatter"} texture
        </p>
        <div className="tile-block">
          <PortraitTile
            cell={6}
            cohort={cohort}
            confidence={mean}
            emotion="neutral"
            grid={12}
            title={`${COHORT_TEXTURES[cohort]} texture at ${(mean * 100).toFixed(0)} per cent mean confidence`}
          />
          <div>
            <h1 className="head head--sm">{COHORT_LABELS[cohort] ?? cohort}</h1>
            <p className="lede">{COHORT_INTROS[cohort] ?? ""}</p>
          </div>
        </div>
      </section>

      {citation && (
        <section className="section--tight" aria-label="Dataset citation">
          <dl className="cite">
            <dt>Investigators</dt>
            <dd>{citation.pi}</dd>
            <dt>Institution</dt>
            <dd>{citation.institution}</dd>
            <dt>Publication</dt>
            <dd>{citation.publication}</dd>
            <dt>Licence</dt>
            <dd>{citation.license}</dd>
            <dt>Record</dt>
            <dd>
              <Link
                className="link"
                href={citation.dataset_url}
                rel="noopener noreferrer"
                target="_blank"
              >
                {citation.dataset_url}
              </Link>
            </dd>
          </dl>
          {citation.redistribution_note && (
            <p className="tag tag--spaced">{citation.redistribution_note}</p>
          )}
        </section>
      )}

      <section className="section" aria-labelledby="records-title">
        <p className="tag" id="records-title">
          {subjects.length} anonymous records · mean confidence{" "}
          {mean.toFixed(3)} · none reviewed
        </p>
        <SubjectRows subjects={subjects} />
      </section>

      <section className="section--tight">
        <p className="tag">
          <Link className="link" href="/">
            Return to the whole field
          </Link>
        </p>
      </section>
    </main>
  );
}
