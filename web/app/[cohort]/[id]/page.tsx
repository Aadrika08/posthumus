import Link from "next/link";

import DotMeter from "@/components/DotMeter";
import KinSidebar from "@/components/KinSidebar";
import PortraitTile from "@/components/PortraitTile";
import { UNCERTAIN_BELOW, loadCorpus } from "@/lib/corpus";
import {
  COHORT_LABELS,
  COHORT_TEXTURES,
  EMOTION_LABELS,
  EMOTIONS,
} from "@/lib/dither";

export function generateStaticParams() {
  return loadCorpus().subjects.map((subject) => ({
    cohort: subject.cohort,
    id: subject.subject_id,
  }));
}

export default async function LetterPage({
  params,
}: {
  params: Promise<{ cohort: string; id: string }>;
}) {
  const { cohort, id } = await params;
  const cohortSubjects = loadCorpus().subjects.filter(
    (subject) => subject.cohort === cohort,
  );
  const subject = cohortSubjects.find((item) => item.subject_id === id);

  if (!subject) {
    return (
      <main className="shell" id="main">
        <section className="section--flush">
          <p className="tag">The archive · absence</p>
          <h1 className="head head--sm">No such mark</h1>
          <p className="lede">
            Participant <code>{id}</code> does not appear in cohort{" "}
            <code>{cohort}</code>.
          </p>
          <p className="tag tag--spaced">
            <Link className="link" href="/">
              Return to the field
            </Link>
          </p>
        </section>
      </main>
    );
  }

  const index = cohortSubjects.indexOf(subject);
  const previous =
    cohortSubjects[(index - 1 + cohortSubjects.length) % cohortSubjects.length];
  const next = cohortSubjects[(index + 1) % cohortSubjects.length];
  const prediction = subject.prediction;
  const confidence = prediction?.mean_confidence ?? 0;
  const dominant = prediction?.dominant_emotion;
  const uncertain = confidence < UNCERTAIN_BELOW;
  // Cleared for publication: a human read it *and* the automated checks passed.
  // A reader approving a flagged draft records the read, not a waiver.
  const cleared = subject.letter?.publication_ready === true;
  const provenance = subject.provenance as Record<string, unknown>;
  const minutes = Math.round(subject.duration_seconds / 60);

  return (
    <main className="shell" id="main">
      <section className="section--flush">
        <p className="tag">
          <Link className="link" href="/">
            Field
          </Link>{" "}
          /{" "}
          <Link className="link" href={`/${cohort}`}>
            {cohort}
          </Link>{" "}
          / {id}
        </p>
        <div className="tile-block">
          <PortraitTile
            cell={7}
            cohort={cohort}
            confidence={confidence}
            emotion={dominant}
            grid={16}
          />
          <div>
            <h1 className="head head--sm">{id}</h1>
            <p className="lede">
              {COHORT_LABELS[cohort] ?? cohort} ·{" "}
              {COHORT_TEXTURES[cohort] ?? "scatter"} texture ·{" "}
              {EMOTION_LABELS[dominant ?? ""] ?? "unread"} at{" "}
              {confidence.toFixed(3)} mean confidence
              {uncertain ? ", below the threshold worth trusting" : ""}.
            </p>
            <p className="tag tag--spaced">
              {subject.dataset} · {minutes} minute
              {minutes === 1 ? "" : "s"} recorded · {subject.n_channels}{" "}
              channels · record {index + 1} of {cohortSubjects.length}
            </p>
          </div>
        </div>
      </section>

      {/* One sentence can no longer cover both groups. A human has now read
          every draft, but 22 carry an automated finding and are not cleared as
          written — so the disclosure states which of the two this page is. */}
      <section className="section--tight" aria-label="Draft disclosure">
        <div className="disclose">
          <strong>
            Generated AI draft, read and approved by a human
            {cleared ? "." : ", not cleared for publication as written."}
          </strong>
          <p>
            A machine wrote this and a person read it. That is not the same as
            {" "}
            {subject.subject_id} having written or agreed to it: it is not
            participant testimony. To request withdrawal or correction, contact{" "}
            <a className="link" href="mailto:hello@aadrikas.space">
              hello@aadrikas.space
            </a>
            .
          </p>
        </div>
      </section>

      <div className="section letter-grid">
        <article>
          <section className="letter" aria-label="Letter">
            <p className="letter__to">To {id},</p>
            {subject.letter?.draft_text ? (
              <>
                {subject.letter.qc_result?.passed === false && (
                  <div className="warn" role="status">
                    <strong>Held for editorial repair</strong>
                    Automated checks flagged:{" "}
                    {subject.letter.qc_result.errors?.join("; ")}. This draft
                    cannot advance to publication.
                  </div>
                )}
                <p className="letter__body">{subject.letter.draft_text}</p>
                <p className="letter__sign">
                  generated draft · {cleared ? "reviewed" : "reviewed, held"} ·{" "}
                  {subject.letter.model_version ?? "model recorded in provenance"}
                  {subject.letter.qc_result?.word_count
                    ? ` · ${subject.letter.qc_result.word_count} words`
                    : ""}
                </p>
              </>
            ) : (
              <>
                <p className="letter__body">
                  No generated draft is available for this participant yet.
                </p>
                <p className="letter__sign">
                  Nothing here speaks for the participant.
                </p>
              </>
            )}
          </section>

          <nav className="pager" aria-label="Adjacent letters">
            <Link href={`/${cohort}/${previous.subject_id}`}>
              <span>Previous</span>
              {previous.subject_id}
            </Link>
            <Link href={`/${cohort}/${next.subject_id}`}>
              <span>Next</span>
              {next.subject_id}
            </Link>
          </nav>
        </article>

        <aside>
          {prediction && (
            <section className="panel" aria-label="Model prediction">
              <p className="panel__title">The machine&apos;s reading</p>
              <div className="reading">
                <span className="reading__emotion">
                  {EMOTION_LABELS[prediction.dominant_emotion] ??
                    prediction.dominant_emotion}
                </span>
                <span className="reading__value">
                  {confidence.toFixed(3)}
                </span>
              </div>
              {EMOTIONS.map((emotion) => {
                const share = prediction.distribution[emotion] ?? 0;
                const lead = emotion === prediction.dominant_emotion;
                return (
                  <p
                    className={lead ? "meter meter--lead" : "meter"}
                    key={emotion}
                  >
                    <span className="meter__label">
                      {EMOTION_LABELS[emotion]}
                    </span>
                    <span className="meter__dots">
                      <DotMeter value={share} />
                    </span>
                    <span className="meter__value">
                      {(share * 100).toFixed(1)}
                    </span>
                  </p>
                );
              })}
              <p>
                Nine numbers that sum to one, counted here in dots so they stay
                countable. A probability distribution is not an account of what
                this person felt.
              </p>
              <p>
                Highest single moment{" "}
                {prediction.highest_confidence_moment.confidence.toFixed(3)} at{" "}
                {Math.round(prediction.highest_confidence_moment.t_seconds)}s ·
                lowest{" "}
                {prediction.lowest_confidence_moment.confidence.toFixed(3)} at{" "}
                {Math.round(prediction.lowest_confidence_moment.t_seconds)}s ·{" "}
                {prediction.epoch_coverage.n_epochs} epochs,{" "}
                {prediction.epoch_coverage.n_rejected} rejected.
              </p>
            </section>
          )}

          <KinSidebar subjectId={subject.subject_id} topKin={subject.top_kin ?? []} />

          <details className="provenance">
            <summary>Provenance and source</summary>
            <dl>
              <dt>Dataset</dt>
              <dd>{String(provenance.dataset ?? "unknown")}</dd>
              <dt>Task</dt>
              <dd>{subject.task}</dd>
              <dt>Duration</dt>
              <dd>{Math.round(subject.duration_seconds)} seconds</dd>
              <dt>Sampling</dt>
              <dd>
                {subject.n_channels} channels at {subject.sampling_rate} Hz
              </dd>
              <dt>Channel policy</dt>
              <dd>{String(provenance.channel_policy ?? "unknown")}</dd>
              <dt>Identifier</dt>
              <dd>{String(provenance.subject_id_strategy ?? "unknown")}</dd>
              {subject.letter?.text_sha256 && (
                <>
                  <dt>Draft hash</dt>
                  <dd>{subject.letter.text_sha256}</dd>
                </>
              )}
            </dl>
            {subject.citation && (
              <p>
                {subject.citation.pi}, {subject.citation.institution}.{" "}
                {subject.citation.publication}. {subject.citation.license}.{" "}
                <Link
                  className="link"
                  href={subject.citation.dataset_url}
                  rel="noopener noreferrer"
                  target="_blank"
                >
                  Open the source record
                </Link>
              </p>
            )}
          </details>

          <section className="panel" aria-label="Withdrawal">
            <p className="panel__title">Claim, correct or withdraw</p>
            <p>
              If you are the participant behind {id}, or authorised to act for
              them, write to{" "}
              <a className="link" href="mailto:hello@aadrikas.space">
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
