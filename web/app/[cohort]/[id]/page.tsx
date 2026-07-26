import Link from "next/link";

import DistributionChart from "@/components/DistributionChart";
import KinSidebar from "@/components/KinSidebar";
import { loadCorpus } from "@/lib/corpus";

export function generateStaticParams() {
  return loadCorpus().subjects.map((subject) => ({
    cohort: subject.cohort,
    id: subject.subject_id,
  }));
}

const LOW_CONFIDENCE_THRESHOLD = 0.35;

export default async function LetterPage({
  params,
}: {
  params: Promise<{ cohort: string; id: string }>;
}) {
  const { cohort, id } = await params;
  const corpus = loadCorpus();
  const cohortSubjects = corpus.subjects.filter(
    (subject) => subject.cohort === cohort,
  );
  const subject = cohortSubjects.find((item) => item.subject_id === id);

  if (!subject) {
    return (
      <main className="prose-shell prose" id="main">
        <p className="eyebrow">The archive / absence</p>
        <h1 className="page-title page-title--small">No such light.</h1>
        <p>
          Participant <code>{id}</code> does not appear in cohort{" "}
          <code>{cohort}</code>.
        </p>
        <Link className="text-link" href="/">
          Return to the constellation
        </Link>
      </main>
    );
  }

  const currentIndex = cohortSubjects.indexOf(subject);
  const previous =
    cohortSubjects[
      (currentIndex - 1 + cohortSubjects.length) % cohortSubjects.length
    ];
  const next = cohortSubjects[(currentIndex + 1) % cohortSubjects.length];
  const prediction = subject.prediction;
  const isLowConfidence =
    prediction !== undefined &&
    prediction.mean_confidence < LOW_CONFIDENCE_THRESHOLD;
  const provenance = subject.provenance as Record<string, unknown>;

  return (
    <main className="letter-shell page-shell" id="main">
      <header className="letter-hero">
        <div>
          <p className="breadcrumb">
            <Link href="/">constellation</Link> /{" "}
            <Link href={`/${cohort}`}>{cohort}</Link> / {id}
          </p>
          <h1 className="page-title">{id}</h1>
        </div>
        <dl className="letter-dateline">
          <div>
            <dt>Source</dt>
            <dd>{subject.dataset}</dd>
          </div>
          <div>
            <dt>Year</dt>
            <dd>{subject.year ?? "unknown"}</dd>
          </div>
          <div>
            <dt>Record</dt>
            <dd>{currentIndex + 1} / {cohortSubjects.length}</dd>
          </div>
        </dl>
      </header>

      <section
        className="disclosure letter-disclosure"
        aria-label="Private preview disclosure"
      >
        <strong>Private preview — generated, unreviewed AI draft.</strong>
        <p>
          This is not participant testimony and is not publication-ready. To
          request withdrawal or correction, contact{" "}
          <a href="mailto:hello@aadrikas.space">hello@aadrikas.space</a>.
        </p>
      </section>

      <div className="letter-layout">
        <article>
          <section className="letter-object" aria-label="Letter">
            <p className="letter-object__address">To {id},</p>
            {subject.letter?.draft_text ? (
              <>
                {subject.letter.qc_result?.passed === false && (
                  <div className="editorial-warning" role="status">
                    <strong>Held for editorial repair.</strong>
                    <span>
                      Automated checks flagged:{" "}
                      {subject.letter.qc_result.errors?.join("; ")}. This draft
                      cannot advance to publication.
                    </span>
                  </div>
                )}
                <div className="letter-object__body">
                  {subject.letter.draft_text}
                </div>
                <p className="letter-object__signature">
                  generated draft / unreviewed /{" "}
                  {subject.letter.model_version ??
                    "model recorded in provenance"}
                </p>
              </>
            ) : (
              <>
                <p>No generated draft is available for this participant yet.</p>
                <p className="letter-object__quiet">
                  This private preview remains explicitly unreviewed and does
                  not speak for the participant.
                </p>
              </>
            )}
          </section>

          <nav className="letter-pagination" aria-label="Adjacent letters">
            <Link href={`/${cohort}/${previous.subject_id}`}>
              <span>Previous light</span>
              ← {previous.subject_id}
            </Link>
            <Link href={`/${cohort}/${next.subject_id}`}>
              <span>Next light</span>
              {next.subject_id} →
            </Link>
          </nav>
        </article>

        <aside className="letter-aside">
          {prediction && (
            <section className="reading-panel" aria-label="Model prediction">
              <p className="rule-label">The machine&apos;s reading</p>
              <div className="reading-panel__dominant">
                <span>{prediction.dominant_emotion}</span>
                <strong>
                  {(prediction.mean_confidence * 100).toFixed(1)}%
                </strong>
              </div>
              <p className="reading-panel__note">
                dominant predicted emotion / mean confidence
                {isLowConfidence && " / uncertain"}
              </p>
              <DistributionChart
                distribution={prediction.distribution}
                dominant={prediction.dominant_emotion}
              />
              <p className="reading-panel__caveat">
                A probability distribution is not an account of what this
                person felt.
              </p>
            </section>
          )}

          <KinSidebar
            subjectId={subject.subject_id}
            topKin={subject.top_kin ?? []}
          />

          <details className="provenance-panel">
            <summary>Provenance &amp; source</summary>
            <dl>
              <dt>subject ID strategy</dt>
              <dd>{String(provenance.subject_id_strategy ?? "unknown")}</dd>
              <dt>dataset</dt>
              <dd>{String(provenance.dataset ?? "unknown")}</dd>
              <dt>task</dt>
              <dd>{subject.task}</dd>
              <dt>duration</dt>
              <dd>{Math.round(subject.duration_seconds)} seconds</dd>
              <dt>channel policy</dt>
              <dd>{String(provenance.channel_policy ?? "unknown")}</dd>
            </dl>
            {subject.citation && (
              <p>
                {subject.citation.pi}, {subject.citation.institution}.{" "}
                {subject.citation.publication}.{" "}
                <Link
                  href={subject.citation.dataset_url}
                  rel="noopener noreferrer"
                  target="_blank"
                >
                  Open source record ↗
                </Link>
              </p>
            )}
          </details>

          <section className="withdrawal-panel" aria-label="Opt-out">
            <p className="rule-label">Claim / correct / withdraw</p>
            <p>
              If you are the participant behind {id}, or authorised to act for
              them, email{" "}
              <a href="mailto:hello@aadrikas.space">
                hello@aadrikas.space
              </a>
              . Takedowns are honoured before publication.
            </p>
          </section>
        </aside>
      </div>
    </main>
  );
}
