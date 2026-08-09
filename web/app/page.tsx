import Link from "next/link";

import Field from "@/components/Field";
import PortraitTile from "@/components/PortraitTile";
import { corpusStats, loadCorpus } from "@/lib/corpus";
import {
  COHORT_LABELS,
  COHORT_TEXTURES,
  COHORTS,
  EMOTION_LABELS,
  EMOTIONS,
} from "@/lib/dither";

const COHORT_TASKS: Record<string, string> = {
  counters: "mental arithmetic",
  imaginers: "imagined movement",
  listeners: "affective music",
  lonely: "auditory attention",
};

export default function Home() {
  const corpus = loadCorpus();
  const stats = corpusStats();

  const nodes = corpus.subjects.map((subject) => ({
    corpusId: subject.corpus_id,
    subjectId: subject.subject_id,
    cohort: subject.cohort,
    emotion: subject.prediction?.dominant_emotion ?? "neutral",
    confidence: subject.prediction?.mean_confidence ?? 0,
  }));

  const edges = corpus.edges.map((edge) => ({
    source: edge.source,
    target: edge.target,
    similarity: edge.similarity,
  }));

  return (
    <main id="main">
      <section className="shell section--flush">
        <h1 className="tag">
          Letters to the Thousand · {stats.subjects} anonymous participants ·{" "}
          {stats.edges} inferred affinities · a classifier that is wrong four
          times in five
        </h1>
        <Field edges={edges} nodes={nodes} />
      </section>

      <section className="shell section">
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
          The field above draws what the machine actually has. Density is
          confidence, so the {stats.uncertain} participants it could barely read
          are nearly all empty space. Texture is the cohort they were filed
          under. The mark itself is the emotion it settled on. There is no
          colour, because the model cannot tell these people apart.
        </p>
      </section>

      <section className="shell section" aria-labelledby="legend-title">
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

      <section className="shell section" aria-labelledby="cohorts-title">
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

      <section className="shell section">
        <p className="lede">
          The map is not a portrait. The confidence score is not a feeling. The
          letter is an address sent into uncertainty, and none of the{" "}
          {stats.subjects} people it is addressed to can answer it.
        </p>
        <p className="tag tag--spaced">
          <Link className="link" href="/the-model">
            The model&apos;s confession
          </Link>{" "}
          ·{" "}
          <Link className="link" href="/uncertain">
            The {stats.uncertain} it could barely read
          </Link>{" "}
          ·{" "}
          <Link className="link" href="/about">
            Method, ethics and withdrawal
          </Link>
        </p>
      </section>
    </main>
  );
}
