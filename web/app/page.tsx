import Link from "next/link";

import Constellation from "@/components/Constellation";
import { loadCorpus } from "@/lib/corpus";

const COHORT_LABELS: Record<string, string> = {
  counters: "The Counters",
  imaginers: "The Imaginers",
  lonely: "The Lonely",
  listeners: "The Listeners",
};

const COHORT_NOTES: Record<string, string> = {
  counters: "mental arithmetic",
  imaginers: "imagined movement",
  lonely: "auditory attention",
  listeners: "affective music",
};

export default function Home() {
  const corpus = loadCorpus();
  const constellation = {
    subjects: corpus.subjects.map((subject) => ({
      corpusId: subject.corpus_id,
      subjectId: subject.subject_id,
      cohort: subject.cohort,
      dominant: subject.prediction?.dominant_emotion ?? null,
      confidence: subject.prediction?.mean_confidence ?? 0,
    })),
    edges: corpus.edges.map((edge) => ({
      source: edge.source,
      target: edge.target,
      similarity: edge.similarity,
      edgeId: edge.edge_id,
    })),
  };
  const cohorts = Array.from(
    new Set(corpus.subjects.map((subject) => subject.cohort)),
  ).sort();
  const lowConfidenceCount = corpus.subjects.filter(
    (subject) =>
      subject.prediction !== undefined &&
      subject.prediction.mean_confidence < 0.35,
  ).length;

  return (
    <main id="main">
      <section className="home-hero page-shell" aria-labelledby="work-title">
        <div className="home-hero__copy">
          <p className="eyebrow">An archive of uncertain readings / 2026</p>
          <h1 className="display-title" id="work-title">
            In Memoriam <em>Anonymi</em>
          </h1>
        </div>
        <div className="home-hero__aside">
          <p className="lede">
            A machine tried to read the inner lives of{" "}
            <strong>{corpus.subjects.length} anonymous people</strong>. What
            remains is a field of guesses, affinities, and letters addressed to
            strangers.
          </p>
          <p className="home-hero__note">
            Each light is a participant. Each line is a likeness invented by a
            model. Enter gently.
          </p>
          <a className="text-link" href="#constellation">
            Descend into the constellation ↓
          </a>
        </div>
      </section>

      <section className="metric-row page-shell" aria-label="Archive at a glance">
        <div className="metric">
          <span className="metric__value">{corpus.subjects.length}</span>
          <span className="metric__label">anonymous participants</span>
        </div>
        <div className="metric">
          <span className="metric__value">{corpus.edges.length}</span>
          <span className="metric__label">algorithmic kinships</span>
        </div>
        <div className="metric">
          <span className="metric__value">{cohorts.length}</span>
          <span className="metric__label">source cohorts</span>
        </div>
        <div className="metric">
          <span className="metric__value">{lowConfidenceCount}</span>
          <span className="metric__label">uncertain readings</span>
        </div>
      </section>

      <section className="constellation-section" id="constellation">
        <div className="constellation-heading page-shell">
          <div>
            <p className="eyebrow">The field / interactive archive</p>
            <h2>Kinships, according to a machine</h2>
          </div>
          <p>
            Move through the field. Hover to identify a light; click to open its
            letter. Filter by cohort to see one experiment at a time.
          </p>
        </div>
        <Constellation corpus={constellation} />
      </section>

      <section className="cohort-index page-shell" aria-labelledby="cohort-title">
        <p className="rule-label" id="cohort-title">
          Four rooms in the archive
        </p>
        <div className="cohort-grid">
          {cohorts.map((cohort, index) => {
            const count = corpus.subjects.filter(
              (subject) => subject.cohort === cohort,
            ).length;
            return (
              <Link className={`cohort-card cohort-card--${cohort}`} href={`/${cohort}`} key={cohort}>
                <span className="cohort-card__number">0{index + 1}</span>
                <span className="cohort-card__title">
                  {COHORT_LABELS[cohort] ?? cohort}
                </span>
                <span className="cohort-card__meta">
                  {count} people · {COHORT_NOTES[cohort]}
                </span>
                <span className="cohort-card__arrow" aria-hidden="true">
                  ↗
                </span>
              </Link>
            );
          })}
        </div>
      </section>

      <section className="home-coda page-shell">
        <p className="home-coda__mark" aria-hidden="true">
          *
        </p>
        <blockquote>
          “The map is not a portrait. The confidence score is not a feeling.
          The letter is an address sent into uncertainty.”
        </blockquote>
        <div className="home-coda__links">
          <Link className="text-link" href="/the-model">
            Read the model&apos;s confession
          </Link>
          <Link className="text-link" href="/uncertain">
            Visit the least certain
          </Link>
          <Link className="text-link" href="/about">
            Method, ethics &amp; withdrawal
          </Link>
        </div>
      </section>
    </main>
  );
}
