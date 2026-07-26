import Link from "next/link";

import { loadCorpus } from "@/lib/corpus";

export function generateStaticParams() {
  return [{}];
}

export default function AboutPage() {
  const corpus = loadCorpus();
  const totalSubjects = corpus.subjects.length;
  const cohorts = Array.from(
    new Set(corpus.subjects.map((s) => s.cohort)),
  ).sort();
  const lowConfidence = corpus.subjects.filter(
    (s) =>
      s.prediction !== undefined &&
      s.prediction.mean_confidence < 0.35,
  ).length;

  return (
    <main
      style={{
        padding: "40px 24px",
        maxWidth: 720,
        margin: "0 auto",
        fontFamily: "Georgia, serif",
        lineHeight: 1.7,
      }}
    >
      <p
        style={{
          color: "#9aa",
          fontFamily: "monospace",
          marginBottom: 4,
        }}
      >
        about / method / ethics / opt-out
      </p>
      <h1 style={{ marginTop: 0 }}>About this work</h1>

      <section>
        <h2>What this site is</h2>
        <p>
          Letters to the Thousand is an art and archive project. It applies a
          machine-learning emotion classifier — trained on one small
          university EEG study — to anonymous EEG recordings from four open
          datasets, then renders the predictions as a force-directed
          constellation with one node per participant. The work is honest
          precisely because the model is confidently wrong: every letter is a
          séance, every prediction a guess.
        </p>
      </section>

      <section>
        <h2>Method</h2>
        <p>
          The classifier is a balanced logistic regression with 70 differential-
          entropy features (5 frequency bands × 14 channels) extracted from
          4-second epochs. It was trained and validated on the FACED dataset
          (123 Chinese university students watching emotional film clips). The
          same preprocessing path is then run on the four projection cohorts
          (Counters, Imaginers, Lonely, Listeners). The full machine-readable
          model card lives at <Link href="/the-model" style={{ color: "#9fc" }}>/the-model</Link>.
        </p>
        <p>
          Cosine similarity between the 9-dimensional prediction distributions
          decides which pairs of strangers get drawn together in the
          constellation. Pairs at or above 0.85 are eligible; each subject
          nominates at most five candidates, while a subject with fewer keeps
          the honest smaller kin list. The deterministic edge policy is
          recorded in <code>docs/releases/v0.4.0-edge-policy.md</code>.
        </p>
      </section>

      <section>
        <h2>What the corpus contains</h2>
        <ul>
          <li>{totalSubjects} unique participants across {cohorts.length} cohorts.</li>
          <li>
            {cohorts.map((c, index) => (
              <span key={c}>
                <Link href={`/${c}`} style={{ color: "#9fc" }}>
                  /{c}
                </Link>
                {index < cohorts.length - 1 ? ", " : ""}
              </span>
            ))}
          </li>
          <li>{corpus.edges.length} cosine edges above 0.85.</li>
          <li>{lowConfidence} subjects read as low-confidence by the model.</li>
          <li>
            Preview letters are generated, unreviewed AI drafts; they are not
            participant testimony or publication-ready.
          </li>
        </ul>
      </section>

      <section>
        <h2>Ethics commitments</h2>
        <ol>
          <li>
            Every dataset is cited; the four eligible cohorts publish their
            citation block on every subject page.
          </li>
          <li>
            No re-identification. The project never tries to triangulate
            identity from the released anonymized data.
          </li>
          <li>
            No invented biography. Letters only use verified metadata and the
            model&apos;s hedged predictions.
          </li>
          <li>
            Every emotional claim is hedged. The model is wrong often; the
            text knows this.
          </li>
          <li>
            The model card is public (see <Link href="/the-model" style={{ color: "#9fc" }}>/the-model</Link>).
          </li>
          <li>
            The Lonely cohort (who self-reported loneliness) is double-read
            during curation.
          </li>
          <li>
            No merchandising of subjects. If the work is sold or exhibited
            commercially, subject identifiers remain unobscured but never
            commodified.
          </li>
        </ol>
      </section>

      <section>
        <h2>Opt out, claim, or request takedown</h2>
        <p>
          The four projection datasets are open and anonymized at source, and
          the project does not collect new data. If you believe you are a
          participant (or a person authorised to act on a participant&apos;s
          behalf) and would like a page withdrawn, redacted, or annotated, the
          contact{" "}
          <a href="mailto:hello@aadrikas.space" style={{ color: "#9fc" }}>
            hello@aadrikas.space
          </a>
          . Include the relevant subject ID if you have it. Every takedown is
          honoured before any further letters are published.
        </p>
        <p style={{ color: "#888" }}>
          This preview has no public publication status. The project team
          records and handles requests through the private review workflow.
        </p>
      </section>

      <section>
        <h2>Acknowledgements</h2>
        <p>
          This work stands on the four open datasets listed on the cohort
          pages, the FACED team&apos;s open event-label protocol, and the
          artists and writers named in <code>docs/manual.md</code> §II. Thank
          you.
        </p>
      </section>

      <p style={{ marginTop: 32 }}>
        <Link href="/" style={{ color: "#9fc" }}>
          ← Back to the constellation
        </Link>
      </p>
    </main>
  );
}
