import Link from "next/link";

import PortraitTile from "@/components/PortraitTile";
import { corpusStats, loadCorpus } from "@/lib/corpus";
import {
  COHORT_LABELS,
  COHORT_TEXTURES,
  COHORTS,
  EMOTION_LABELS,
  EMOTIONS,
} from "@/lib/dither";
import { buildFieldLayout } from "@/lib/layout";

export const metadata = {
  title: "About",
};

const COHORT_TASKS: Record<string, string> = {
  counters: "mental arithmetic",
  imaginers: "imagined movement",
  listeners: "affective music",
  lonely: "auditory attention",
};

const LAYOUT_METHODS: Record<string, string> = {
  force: "a force-directed simulation of those affinities",
  stress:
    "a stress-majorised embedding of the distances between people implied by those affinities",
};

export default function AboutPage() {
  const corpus = loadCorpus();
  const stats = corpusStats();
  const layout = buildFieldLayout(corpus);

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

      <section className="section">
        <h2 className="head">
          Every mark
          <br />
          is a guess
        </h2>
        <p className="lede">
          These {stats.subjects} people contributed their recordings to open
          science and were never asked about any of this. A deliberately weak
          emotion classifier read those recordings, assigned each person a
          feeling it had no way to know, and then wrote them a letter about it.
        </p>
        <p className="lede">
          The field draws what the machine actually has, and nothing it does
          not. There is no colour, because the model cannot tell these people
          apart.
        </p>
      </section>

      <section className="section prose">
        <h2>What this is</h2>
        <p>
          Posthumous applies a machine-learning emotion classifier,
          trained on one small university EEG study, to anonymous recordings
          from four open datasets. Its predictions become a field of marks and
          one letter per participant. The work is honest only when it admits
          that every prediction is a guess.
        </p>
        <p>
          Letters are generated AI drafts. Every one has now been read by a
          human, and the 22 carrying an automated finding are not cleared for
          publication as written. They are not
          participant testimony and are not publication-ready.
        </p>

        <h2>How to read the field</h2>
        <p>
          The <Link className="link" href="/">field</Link> is a landscape of{" "}
          {stats.subjects} people. It is one image of one thing: the shape of
          the model&apos;s own uncertainty.
        </p>
        <p>
          <strong>Where a person stands</strong> comes from the affinity graph.
          Cosine similarity between two nine-dimensional prediction
          distributions decides who is drawn near whom, and the field is{" "}
          {LAYOUT_METHODS[layout.method] ?? "an embedding of those affinities"}.
          People the classifier read similarly end up as neighbours. Nobody is
          placed by hand and nobody is placed at random — the layout is computed
          once when the site is built, so the same person is always in the same
          place.
        </p>
        <p>
          <strong>How high the ground rises</strong> comes from confidence.
          Mean confidence across this corpus runs from 0.196 to 0.826, but the
          median is 0.255 and {stats.uncertain} of {stats.subjects} people sit
          below 0.35 — drawn to scale, the whole archive would be a flat plain
          with eight spikes. So elevation uses a deliberately nonlinear map:
          six parts a person&apos;s rank among all {stats.subjects} confidences,
          four parts the raw value flattened by a 0.35 power, the sum raised to
          1.5. That stretches the spacing between people the
          model barely distinguished. It never reorders them: more confident is
          always higher, and the numbers themselves are printed unaltered on
          every letter page.
        </p>
        <p>
          A single person raises only a narrow peak. The massif in the middle
          of the field is not one confident participant — it is the crowd of
          people the classifier lumped together, their small elevations piled
          on top of each other. The sharp outlying spurs are the handful it was
          most certain about, and certainty here means an unusual prediction,
          which is exactly what pushes someone to the edge of the affinity
          graph. The most confident readings are the loneliest ones.
        </p>
        <p>
          Density is the same claim again: the ground is dithered, so a
          confident region prints as a near-solid surface and an uncertain one
          breaks up into scattered marks. Affinity lines between neighbours
          appear only when you come close to them. Participants are almost
          indistinguishable from the terrain until the cursor finds one, which
          is the honest relation between a person and a dataset.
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
      </section>

      <section className="section" aria-labelledby="legend-title">
        <p className="tag" id="legend-title">
          How to read a mark
        </p>
        <div className="legend">
          <div className="legend__group">
            <p className="legend__title">Nine marks, nine predicted emotions</p>
            <ul className="legend__list">
              {EMOTIONS.map((emotion) => (
                <li key={emotion}>
                  <PortraitTile
                    cell={14}
                    cohort="counters"
                    confidence={1}
                    emotion={emotion}
                    grid={1}
                    title={`${EMOTION_LABELS[emotion]} mark`}
                  />
                  {EMOTION_LABELS[emotion]}
                </li>
              ))}
            </ul>
          </div>
          <div className="legend__group">
            <p className="legend__title">Four textures, four source datasets</p>
            <ul className="legend__list">
              {COHORTS.map((cohort) => (
                <li key={cohort}>
                  <PortraitTile
                    cell={5}
                    cohort={cohort}
                    confidence={0.5}
                    emotion="neutral"
                    grid={8}
                    title={`${COHORT_TEXTURES[cohort]} texture`}
                  />
                  {COHORT_TEXTURES[cohort]}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="section prose">
        <h2>Why it is drawn at one bit</h2>
        <p>
          The site has no colour. Density stands for confidence, texture for the
          dataset a person was filed under, and the shape of each mark for the
          emotion the classifier chose. A palette that gave every cohort its own
          confident hue would claim the model can tell these people apart. It
          cannot, and neither can this archive.
        </p>
      </section>

      <section className="section" aria-labelledby="cohorts-title">
        <p className="tag" id="cohorts-title">
          Four rooms in the archive
        </p>
        <div className="cohorts">
          {COHORTS.map((cohort) => {
            const members = corpus.subjects.filter(
              (subject) => subject.cohort === cohort,
            );
            const mean =
              members.reduce(
                (sum, subject) => sum + (subject.prediction?.mean_confidence ?? 0),
                0,
              ) / Math.max(1, members.length);
            return (
              <Link className="cohort" href={`/${cohort}`} key={cohort}>
                <PortraitTile
                  cell={5}
                  cohort={cohort}
                  confidence={mean}
                  emotion="neutral"
                  grid={8}
                  title={`${COHORT_TEXTURES[cohort]} texture at ${(mean * 100).toFixed(0)} per cent mean confidence`}
                />
                <span>
                  <span className="cohort__name">
                    {COHORT_LABELS[cohort] ?? cohort}
                  </span>
                  <span className="cohort__meta">
                    {members.length} people · {COHORT_TASKS[cohort]} · mean
                    confidence {mean.toFixed(3)}
                  </span>
                </span>
              </Link>
            );
          })}
        </div>
      </section>

      <section className="section prose">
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

      <section className="section">
        <p className="lede">
          The map is not a portrait. The confidence score is not a feeling. The
          letter is an address sent into uncertainty, and none of the{" "}
          {stats.subjects} people it is addressed to can answer it.
        </p>
        <p className="tag tag--spaced">
          <Link className="link" href="/">
            Return to the field
          </Link>{" "}
          ·{" "}
          <Link className="link" href="/the-model">
            The model&apos;s confession
          </Link>{" "}
          ·{" "}
          <Link className="link" href="/uncertain">
            The {stats.uncertain} it could barely read
          </Link>
        </p>
      </section>
    </main>
  );
}
