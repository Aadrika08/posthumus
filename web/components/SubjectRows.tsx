import Link from "next/link";

import DotMeter from "@/components/DotMeter";
import type { Subject } from "@/lib/corpus";
import { COHORT_LABELS, EMOTION_LABELS } from "@/lib/dither";

/**
 * The archive as a dot-density list: each participant a row, each row a
 * confidence counted out in twenty marks. Sorting by confidence makes the
 * page fade as you scroll, which is the shape of the corpus.
 */
export default function SubjectRows({
  subjects,
  note = "emotion",
}: {
  subjects: Subject[];
  note?: "emotion" | "cohort";
}) {
  return (
    <ol className="rows">
      {subjects.map((subject, index) => {
        const confidence = subject.prediction?.mean_confidence ?? 0;
        const emotion = subject.prediction?.dominant_emotion;
        return (
          <li className="row" key={subject.corpus_id}>
            <Link
              className="row__link"
              href={`/${subject.cohort}/${subject.subject_id}`}
            >
              <span className="row__index">
                {String(index + 1).padStart(3, "0")}
              </span>
              <span className="row__id">{subject.subject_id}</span>
              <span className="row__dots">
                <DotMeter total={20} value={confidence} />
              </span>
              <span className="row__note">
                {note === "cohort"
                  ? (COHORT_LABELS[subject.cohort] ?? subject.cohort)
                  : (EMOTION_LABELS[emotion ?? ""] ?? "unread")}
              </span>
              <span className="row__value">{confidence.toFixed(3)}</span>
            </Link>
          </li>
        );
      })}
    </ol>
  );
}
