import Link from "next/link";

import { COHORTS, COHORT_LABELS } from "@/lib/dither";
import type { FieldPoint } from "@/lib/layout";

/**
 * Every participant, as a real link.
 *
 * A canvas is one element to a screen reader and unreachable by keyboard, so
 * the archive keeps a second, semantic copy of itself. It is clipped out of
 * the picture rather than hidden, so it still carries to assistive technology
 * and still takes focus — and the moment anything inside it is focused it
 * comes back into view, which is also how a keyboard visitor navigates the
 * field. Reduced-motion visitors get it on screen from the start.
 */
export default function FieldIndex({ points }: { points: FieldPoint[] }) {
  return (
    <nav aria-label={`All ${points.length} participants`} className="field-index">
      <p className="field-index__lead">
        The field is a landscape of {points.length} participants. Elevation is
        the confidence of the model&apos;s guess; position is the affinity it
        inferred between people. Every participant is listed here.
      </p>
      {COHORTS.map((cohort) => {
        const members = points.filter((point) => point.cohort === cohort);
        return (
          <div key={cohort}>
            <p className="tag">
              {COHORT_LABELS[cohort] ?? cohort} · {members.length}
            </p>
            <ul className="field-index__list">
              {members.map((point) => (
                <li key={point.corpusId}>
                  <Link href={`/${point.cohort}/${point.subjectId}`}>
                    {point.subjectId}
                    <span className="visually-hidden">
                      , {point.emotion} at {point.confidence.toFixed(3)}{" "}
                      confidence
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        );
      })}
    </nav>
  );
}
