import { COHORT_TEXTURES, EMOTION_LABELS, tilePath } from "@/lib/dither";

/**
 * One participant as the archive can actually draw them: density is the
 * confidence behind the reading, texture is the cohort they were filed
 * under, glyph is the emotion the classifier reached for. Nothing here is
 * a likeness, and nothing here came from them.
 */
export default function PortraitTile({
  cohort,
  emotion,
  confidence,
  grid = 16,
  cell = 7,
  dim = false,
  title,
}: {
  cohort: string;
  emotion?: string;
  confidence: number;
  grid?: number;
  cell?: number;
  dim?: boolean;
  title?: string;
}) {
  const size = grid * cell;
  const d = tilePath({ cohort, emotion, confidence, grid, cell });
  const description =
    title ??
    `${COHORT_TEXTURES[cohort] ?? "scatter"} texture, ${
      EMOTION_LABELS[emotion ?? ""] ?? "unlabelled"
    } glyph, ${(confidence * 100).toFixed(1)} per cent mean confidence`;

  return (
    <svg
      aria-label={description}
      className={dim ? "tile tile--dim" : "tile"}
      height={size}
      role="img"
      viewBox={`0 0 ${size} ${size}`}
      width={size}
    >
      <path
        d={d}
        fill="none"
        stroke="currentColor"
        strokeLinecap="square"
        strokeWidth={Math.max(1, cell / 5)}
      />
    </svg>
  );
}
