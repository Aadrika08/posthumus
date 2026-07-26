import Link from "next/link";

import { loadCorpus } from "@/lib/corpus";

export default function AboutPage() {
  const corpus = loadCorpus();
  const cohorts = Array.from(
    new Set(corpus.subjects.map((subject) => subject.cohort)),
  ).sort();
  const lowConfidence = corpus.subjects.filter(
    (subject) =>
      subject.prediction !== undefined &&
      subject.prediction.mean_confidence < 0.35,
  ).length;

  return (
    <main className="prose-shell prose" id="main">
      <header className="prose-hero">
        <p className="eyebrow">Method / ethics / limits / withdrawal</p>
        <h1 className="page-title">About this work</h1>
        <p className="lede">
          An art and archive project about the distance between a body, its
          data, and the story a machine tells about both.
        </p>
      </header>

      <section>
        <h2>What this is</h2>
        <p>
          In Memoriam Anonymi applies a machine-learning emotion classifier,
          trained on one small university EEG study, to anonymous recordings
          from four open datasets. Its predictions become a constellation and
          one letter per participant. The work is honest only when it admits
          that every prediction is a guess.
        </p>
      </section>

      <section>
        <h2>Method</h2>
        <p>
          The classifier is balanced logistic regression over 70
          differential-entropy features: five frequency bands across fourteen
          channels, extracted from four-second epochs. It was trained on the
          FACED dataset, then projected onto the Counters, Imaginers, Lonely,
          and Listeners cohorts.
        </p>
        <p>
          Cosine similarity between nine-dimensional prediction distributions
          decides which strangers are drawn together. Pairs at or above 0.85
          are eligible. Each person nominates at most five algorithmic kin. The{" "}
          <Link href="/the-model">full model confession</Link> records the
          details and limitations.
        </p>
      </section>

      <section>
        <h2>The corpus, now</h2>
        <div className="about-facts">
          <p>
            <strong>{corpus.subjects.length}</strong>
            anonymous participants
          </p>
          <p>
            <strong>{corpus.edges.length}</strong>
            predicted affinities
          </p>
          <p>
            <strong>{lowConfidence}</strong>
            low-confidence readings
          </p>
          <p>
            <strong>{cohorts.length}</strong>
            source cohorts
          </p>
        </div>
        <p>
          Preview letters are generated, unreviewed AI drafts. They are not
          participant testimony and are not publication-ready.
        </p>
      </section>

      <section>
        <h2>Seven commitments</h2>
        <ol className="commitment-list">
          <li>Every source dataset is cited on its cohort and subject pages.</li>
          <li>No attempt is made to re-identify an anonymous participant.</li>
          <li>No biography is invented beyond verified source metadata.</li>
          <li>Claims about feeling remain hedged because the model may be wrong.</li>
          <li>The model card and its limitations remain readable.</li>
          <li>The Lonely cohort receives a distinct second editorial reading.</li>
          <li>Subject identifiers are never turned into merchandise.</li>
        </ol>
      </section>

      <section className="withdrawal-callout">
        <p className="eyebrow">A standing invitation</p>
        <h2>Claim, correct, or leave.</h2>
        <p>
          If you believe you are a participant, or are authorised to act for
          one, you may request withdrawal, redaction, or annotation. Email{" "}
          <a href="mailto:hello@aadrikas.space">hello@aadrikas.space</a> and
          include the relevant subject ID if you have it. Every takedown is
          honoured before publication.
        </p>
        <p>
          This private preview has no public publication status. Requests are
          handled through the project&apos;s private review workflow.
        </p>
      </section>

      <p>
        <Link className="text-link" href="/">
          ← Return to the constellation
        </Link>
      </p>
    </main>
  );
}
