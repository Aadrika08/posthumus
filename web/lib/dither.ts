// The 1-bit rendering system.
//
// Three real variables, three encodings, no colour:
//   density  = mean_confidence   -> how many cells of 16 are inked
//   matrix   = cohort            -> which cells get inked first (the texture)
//   glyph    = dominant emotion  -> what mark is drawn in an inked cell
//
// Every matrix below is a permutation of 0..15, so a threshold of L always
// inks exactly L cells out of 16 regardless of cohort. The texture differs;
// the density stays honest.

export const CELL = 8; // px, the lattice both the canvas and the page sit on

/* ------------------------------------------------------------------ cohorts */

export const COHORTS = ["counters", "imaginers", "listeners", "lonely"] as const;
export type Cohort = (typeof COHORTS)[number];

export const COHORT_LABELS: Record<string, string> = {
  counters: "The counters",
  imaginers: "The imaginers",
  listeners: "The listeners",
  lonely: "The lonely",
};

export const COHORT_TEXTURES: Record<string, string> = {
  counters: "checker",
  imaginers: "diagonal",
  listeners: "scanline",
  lonely: "scatter",
};

type Matrix = readonly (readonly number[])[];

// counters — checker: the even-parity cells fill before any odd one.
const CHECKER: Matrix = [
  [0, 8, 4, 12],
  [10, 2, 14, 6],
  [1, 9, 5, 13],
  [11, 3, 15, 7],
];

// imaginers — diagonal: cells fill along (x + y) % 4 bands.
const DIAGONAL: Matrix = [
  [0, 4, 8, 12],
  [6, 10, 14, 2],
  [9, 13, 1, 5],
  [15, 3, 7, 11],
];

// listeners — scanline: whole rows fill at a time, in the order 0, 2, 1, 3.
const SCANLINE: Matrix = [
  [0, 2, 1, 3],
  [8, 10, 9, 11],
  [4, 6, 5, 7],
  [12, 14, 13, 15],
];

// lonely — scatter: the classic Bayer matrix, maximum dispersion.
const SCATTER: Matrix = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

const MATRICES: Record<string, Matrix> = {
  counters: CHECKER,
  imaginers: DIAGONAL,
  listeners: SCANLINE,
  lonely: SCATTER,
};

export function matrixFor(cohort: string): Matrix {
  return MATRICES[cohort] ?? SCATTER;
}

/** Mean confidence (0..1) to an ink level (1..16 cells of every 16). */
export function levelFor(confidence: number): number {
  // Floored at 1: a participant the model could not read at all still gets a
  // mark. Vanishing them entirely would be a worse claim than the one we mean.
  return Math.min(16, Math.max(1, Math.round(confidence * 16)));
}

/** Is the lattice cell at (x, y) inked at this level? */
export function isOn(x: number, y: number, level: number, matrix: Matrix): boolean {
  const mx = ((x % 4) + 4) % 4;
  const my = ((y % 4) + 4) % 4;
  return matrix[my][mx] < level;
}

/* ------------------------------------------------------------------ emotions */

// The locked vocabulary, in the order the pipeline emits it.
export const EMOTIONS = [
  "amusement",
  "inspiration",
  "joy",
  "tenderness",
  "anger",
  "fear",
  "disgust",
  "sadness",
  "neutral",
] as const;

export type Emotion = (typeof EMOTIONS)[number];

export const EMOTION_LABELS: Record<string, string> = {
  amusement: "Amusement",
  inspiration: "Inspiration",
  joy: "Joy",
  tenderness: "Tenderness",
  anger: "Anger",
  fear: "Fear",
  disgust: "Disgust",
  sadness: "Sadness",
  neutral: "Neutral",
};

/* -------------------------------------------------------------------- glyphs */

// A glyph is a set of strokes in unit space (-1..1), drawn with square caps so
// the shortest stroke reads as a square dot. One geometry, rendered to both
// SVG paths and canvas.
type Stroke = readonly [number, number, number, number];

const GLYPHS = {
  dot: [[-0.02, 0, 0.02, 0]],
  plus: [
    [-1, 0, 1, 0],
    [0, -1, 0, 1],
  ],
  cross: [
    [-1, -1, 1, 1],
    [-1, 1, 1, -1],
  ],
  vbar: [[0, -1, 0, 1]],
  hbar: [[-1, 0, 1, 0]],
  ring: [
    [-1, -1, 1, -1],
    [1, -1, 1, 1],
    [1, 1, -1, 1],
    [-1, 1, -1, -1],
  ],
  caret: [
    [-1, 1, 0, -1],
    [0, -1, 1, 1],
  ],
  slash: [[-1, 1, 1, -1]],
  backslash: [[-1, -1, 1, 1]],
} satisfies Record<string, readonly Stroke[]>;

export type GlyphName = keyof typeof GLYPHS;

// The emotion-to-glyph assignment is arbitrary, as the model's own categories
// largely are. Only `neutral` is deliberate: the plainest mark for the label
// the classifier reaches for most often (80 of 265).
export const EMOTION_GLYPHS: Record<string, GlyphName> = {
  neutral: "dot",
  tenderness: "plus",
  anger: "cross",
  sadness: "vbar",
  joy: "hbar",
  amusement: "caret",
  inspiration: "slash",
  fear: "backslash",
  disgust: "ring",
};

export function glyphFor(emotion: string | undefined): GlyphName {
  return (emotion && EMOTION_GLYPHS[emotion]) || "dot";
}

/** SVG path data for one glyph centred at (cx, cy) with arm length r. */
export function glyphPath(glyph: GlyphName, cx: number, cy: number, r: number): string {
  let d = "";
  for (const [x1, y1, x2, y2] of GLYPHS[glyph] as readonly Stroke[]) {
    d += `M${round(cx + x1 * r)} ${round(cy + y1 * r)}L${round(cx + x2 * r)} ${round(cy + y2 * r)}`;
  }
  return d;
}

/** The same glyph, traced into an already-open canvas path. */
export function traceGlyph(
  ctx: CanvasRenderingContext2D,
  glyph: GlyphName,
  cx: number,
  cy: number,
  r: number,
): void {
  for (const [x1, y1, x2, y2] of GLYPHS[glyph] as readonly Stroke[]) {
    ctx.moveTo(cx + x1 * r, cy + y1 * r);
    ctx.lineTo(cx + x2 * r, cy + y2 * r);
  }
}

function round(n: number): number {
  return Math.round(n * 100) / 100;
}

/* --------------------------------------------------------------------- tiles */

export interface TileSpec {
  cohort: string;
  emotion: string | undefined;
  confidence: number;
  /** Cells per side. */
  grid: number;
  /** Px per cell. */
  cell: number;
}

/**
 * SVG path data for a whole portrait tile: one participant rendered as the
 * only three things the archive actually knows how to draw about them.
 */
export function tilePath({ cohort, emotion, confidence, grid, cell }: TileSpec): string {
  const matrix = matrixFor(cohort);
  const level = levelFor(confidence);
  const glyph = glyphFor(emotion);
  const arm = cell * 0.3;
  let d = "";
  for (let y = 0; y < grid; y += 1) {
    for (let x = 0; x < grid; x += 1) {
      if (!isOn(x, y, level, matrix)) continue;
      d += glyphPath(glyph, x * cell + cell / 2, y * cell + cell / 2, arm);
    }
  }
  return d;
}
