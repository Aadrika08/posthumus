import Link from "next/link";

import { corpusStats } from "@/lib/corpus";

export const metadata = {
  title: "About",
};

export default function AboutPage() {
  const stats = corpusStats();

  return (
    <main className="shell" id="main">
      <section className="section--flush">
        <p className="tag">Method · ethics · limits · withdrawal</p>
        <h1 className="head head--sm">About this work</h1>
        <p className="lede">
          An art and archive project about the distance between a body, its
          data, and the story a machine tells about both.
        </p>
      </section>

      <section className="section--tight">
        <dl className="ramp">
          <div className="ramp__item">
            <dt>Participants</dt>
            <dd>{stats.subjects}</dd>
          </div>
          <div className="ramp__item">
            <dt>Predicted affinities</dt>
            <dd>{stats.edges}</dd>
          </div>
          <div className="ramp__item">
            <dt>Below 0.35 confidence</dt>
            <dd>{stats.uncertain}</dd>
          </div>
          <div className="ramp__item">
            <dt>Held for repair</dt>
            <dd>{stats.flagged}</dd>
          </div>
          <div className="ramp__item">
            <dt>Reviewed by a human</dt>
            <dd>{stats.reviewed}</dd>
          </div>
        </dl>
      </section>

      <section className="section prose">
        <h2>What this is</h2>
        <p>
          Letters to the Thousand applies a machine-learning emotion classifier,
          trained on one small university EEG study, to anonymous recordings
          from four open datasets. Its predictions become a field of marks and
          one letter per participant. The work is honest only when it admits
          that every prediction is a guess.
        </p>
        <p>
          Preview letters are generated, unreviewed AI drafts. They are not
          participant testimony and are not publication-ready.
        </p>

        <h2>Method</h2>
        <p>
          The classifier is balanced logistic regression over 70
          differential-entropy features: five frequency bands across fourteen
          channels, extracted from four-second epochs. It was trained on the
          FACED dataset, then projected onto the counters, imaginers, lonely and
          listeners cohorts. It scores 0.198 accuracy against a nine-class
          chance baseline of 0.111.
        </p>
        <p>
          Cosine similarity between nine-dimensional prediction distributions
          decides which strangers are drawn together. Pairs at or above 0.85 are
          eligible, and each person nominates at most five algorithmic kin. The{" "}
          <Link className="link" href="/the-model">
            full model confession
          </Link>{" "}
          records the details and the limitations.
        </p>

        <h2>Why it is drawn at one bit</h2>
        <p>
          The site has no colour. Density stands for confidence, texture for the
          dataset a person was filed under, and the shape of each mark for the
          emotion the classifier chose. A palette that gave every cohort its own
          confident hue would claim the model can tell these people apart. It
          cannot, and neither can this archive.
        </p>

        <h2>Seven commitments</h2>
        <ol>
          <li>Every source dataset is cited on its cohort and subject pages.</li>
          <li>No attempt is made to re-identify an anonymous participant.</li>
          <li>No biography is invented beyond verified source metadata.</li>
          <li>
            Claims about feeling remain hedged because the model may be wrong.
          </li>
          <li>The model card and its limitations remain readable.</li>
          <li>The lonely cohort receives a distinct second editorial reading.</li>
          <li>Subject identifiers are never turned into merchandise.</li>
        </ol>

        <h2>Claim, correct, or leave</h2>
        <p>
          If you believe you are a participant, or are authorised to act for
          one, you may request withdrawal, redaction, or annotation. Write to{" "}
          <a className="link" href="mailto:hello@aadrikas.space">
            hello@aadrikas.space
          </a>{" "}
          and include the relevant subject ID if you have it. Every takedown is
          honoured before publication.
        </p>
        <p>
          This private preview has no public publication status. Requests are
          handled through the project&apos;s private review workflow.
        </p>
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
