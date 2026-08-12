// The spatial layout of the field.
//
// Two real variables decide where a person sits and how tall they stand:
//   x, z  = an embedding of the affinity graph   -> who is near whom
//   y     = a nonlinear map of mean_confidence   -> how far the model committed
//
// Everything here is deterministic. There is no Math.random(), the PRNG is
// seeded with a constant, and the whole module runs once at build time inside
// the server component, so the 265 coordinates are baked into the static HTML.
// Refreshing the page cannot rearrange anybody.

import type { Corpus } from "./corpus.ts";

/* ------------------------------------------------------------------- shape */

export interface FieldPoint {
  corpusId: string;
  subjectId: string;
  cohort: string;
  emotion: string;
  confidence: number;
  /** Affinity embedding, in world units, centred on the origin. */
  x: number;
  z: number;
  /**
   * How tall this person's own contribution to the terrain is. Not their
   * final height: the surface they sit on is the sum of every nearby person's
   * amplitude, which is what turns the crowded graph core into one massif and
   * leaves the confident outliers on the rim as isolated spurs.
   */
  amplitude: number;
  /** 0..1. Mark size and local point density. Confidence, not position. */
  prominence: number;
  degree: number;
}

export interface FieldLink {
  /** Indices into `points`. */
  a: number;
  b: number;
  /** Remapped similarity, 0..1. */
  w: number;
}

export interface FieldLayout {
  points: FieldPoint[];
  links: FieldLink[];
  /** Distance from the origin to the outermost participant. */
  radius: number;
  /** Which embedding survived the blob check. Reported on /about. */
  method: "force" | "stress";
  /** Mean nearest-neighbour distance over radius. Higher is better spread. */
  spread: number;
  /** Fraction of people inside the inner 40% of the radius. Lower is better. */
  core: number;
}

/* --------------------------------------------------------------- constants */

/** World radius the embedding is normalised into. */
export const FIELD_RADIUS = 100;

/** Tallest possible peak, in the same world units as FIELD_RADIUS. */
export const MAX_ELEVATION = 34;

// Confidence lives in [0.196, 0.826] with a median of 0.255 and 92.5% of the
// corpus below 0.35. Mapping that range linearly would render a flat plain
// with eight spikes. Rank keeps the crowd separable from each other; the
// magnitude term keeps the outliers genuinely, visibly taller. Both terms are
// monotone in confidence, so the ordering is never falsified — only the
// spacing is stretched, and /about says so.
const RANK_WEIGHT = 0.6;
const MAGNITUDE_WEIGHT = 1 - RANK_WEIGHT;
const MAGNITUDE_GAMMA = 0.35;
const ELEVATION_GAMMA = 1.5;

// Similarity is reported in [0.85, 0.998]. Rescaled to [0, 1] and steepened,
// so the closest kin actually pull harder than the merely eligible instead of
// all 910 edges having effectively the same strength.
const SIM_FLOOR = 0.85;
const SIM_SPAN = 0.148;
const SIM_GAMMA = 1.5;

// A layout counts as collapsed if people are packed tighter than this relative
// to the field radius, or if this much of the corpus is crammed into the inner
// 40%. A uniform disc of 265 points sits near spread 0.05 / core 0.16.
const MIN_SPREAD = 0.026;
const MAX_CORE = 0.55;

const SEED = 0x1eaf;

/* -------------------------------------------------------------------- prng */

function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* --------------------------------------------------------------- elevation */

export function weightFor(similarity: number): number {
  const t = Math.min(1, Math.max(0, (similarity - SIM_FLOOR) / SIM_SPAN));
  return Math.pow(t, SIM_GAMMA);
}

/**
 * Confidence to elevation. Confidence governs height and prominence and
 * nothing else — in particular it never widens a participant's terrain
 * kernel, because a broad kernel would smear the confident outliers into soft
 * mounds instead of the sharp peripheral spurs the field is built around.
 */
export function elevationFor(
  confidence: number,
  rank: number,
  min: number,
  max: number,
): number {
  const magnitude = Math.pow(
    Math.min(1, Math.max(0, (confidence - min) / Math.max(1e-9, max - min))),
    MAGNITUDE_GAMMA,
  );
  const t = RANK_WEIGHT * rank + MAGNITUDE_WEIGHT * magnitude;
  return MAX_ELEVATION * Math.pow(t, ELEVATION_GAMMA);
}

/* ------------------------------------------------------------------ metrics */

/**
 * Centre, then scale so the 95th percentile of the radius lands on
 * FIELD_RADIUS. Not the maximum: one participant has no affinity edge at all
 * and is deliberately exiled to the rim, and scaling to *them* would squeeze
 * the other 264 into the middle third of the field and make a perfectly good
 * embedding read as a blob. Anything past the rim is pulled back to 1.25R so
 * an outlier stays a visible spur instead of leaving the map.
 */
function normalise(xs: Float64Array, zs: Float64Array): void {
  const n = xs.length;
  centre(xs, zs);
  const radii = new Float64Array(n);
  for (let i = 0; i < n; i += 1) radii[i] = Math.hypot(xs[i], zs[i]);
  const sorted = Float64Array.from(radii).sort();
  const p95 = sorted[Math.floor(0.95 * (n - 1))];
  const scale = FIELD_RADIUS / Math.max(1e-9, p95);
  const limit = FIELD_RADIUS * 1.25;
  for (let i = 0; i < n; i += 1) {
    let x = xs[i] * scale;
    let z = zs[i] * scale;
    const r = Math.hypot(x, z);
    if (r > limit) {
      x = (x / r) * limit;
      z = (z / r) * limit;
    }
    xs[i] = x;
    zs[i] = z;
  }
}

function measure(xs: Float64Array, zs: Float64Array) {
  const n = xs.length;
  let radius = 0;
  for (let i = 0; i < n; i += 1) {
    radius = Math.max(radius, Math.hypot(xs[i], zs[i]));
  }
  let nearestSum = 0;
  let inCore = 0;
  for (let i = 0; i < n; i += 1) {
    let nearest = Infinity;
    for (let j = 0; j < n; j += 1) {
      if (i === j) continue;
      const d = Math.hypot(xs[i] - xs[j], zs[i] - zs[j]);
      if (d < nearest) nearest = d;
    }
    nearestSum += nearest;
    if (Math.hypot(xs[i], zs[i]) < radius * 0.4) inCore += 1;
  }
  return {
    radius,
    spread: nearestSum / n / Math.max(1e-9, radius),
    core: inCore / n,
  };
}

/* ------------------------------------------------------- force-directed try */

export function forceLayout(n: number, links: FieldLink[]) {
  const random = mulberry32(SEED);
  const xs = new Float64Array(n);
  const zs = new Float64Array(n);
  const fx = new Float64Array(n);
  const fz = new Float64Array(n);

  // A jittered ring, so no two people start on top of each other and the
  // repulsion term has a defined direction from step one.
  const GOLDEN_ANGLE = 2.399963229728653;
  for (let i = 0; i < n; i += 1) {
    const angle = i * GOLDEN_ANGLE;
    const r = FIELD_RADIUS * Math.sqrt((i + 0.5) / n) * (0.85 + random() * 0.3);
    xs[i] = Math.cos(angle) * r;
    zs[i] = Math.sin(angle) * r;
  }

  const k = Math.sqrt((Math.PI * FIELD_RADIUS * FIELD_RADIUS) / n);
  const ITERATIONS = 500;

  for (let step = 0; step < ITERATIONS; step += 1) {
    fx.fill(0);
    fz.fill(0);

    for (let i = 0; i < n; i += 1) {
      for (let j = i + 1; j < n; j += 1) {
        let dx = xs[i] - xs[j];
        let dz = zs[i] - zs[j];
        let d = Math.hypot(dx, dz);
        if (d < 1e-6) {
          dx = 1e-3;
          dz = 0;
          d = 1e-3;
        }
        const push = (k * k) / d / d;
        fx[i] += dx * push;
        fz[i] += dz * push;
        fx[j] -= dx * push;
        fz[j] -= dz * push;
      }
    }

    for (const { a, b, w } of links) {
      const dx = xs[a] - xs[b];
      const dz = zs[a] - zs[b];
      const d = Math.max(1e-6, Math.hypot(dx, dz));
      const pull = (w * d) / k;
      fx[a] -= dx * pull;
      fz[a] -= dz * pull;
      fx[b] += dx * pull;
      fz[b] += dz * pull;
    }

    // Cooling: big rearrangements early, fine settling late.
    const temp = (FIELD_RADIUS / 6) * Math.pow(1 - step / ITERATIONS, 1.6);
    for (let i = 0; i < n; i += 1) {
      const d = Math.max(1e-9, Math.hypot(fx[i], fz[i]));
      const scale = Math.min(d, temp) / d;
      xs[i] += fx[i] * scale;
      zs[i] += fz[i] * scale;
    }
  }

  normalise(xs, zs);
  return { xs, zs, ...measure(xs, zs) };
}

/* ---------------------------------------------- weighted-distance embedding */

/**
 * All-pairs shortest path over the affinity graph, where a strong affinity is
 * a *short* edge. Non-adjacent pairs inherit the distance of the path between
 * them, which is what lets a near-clique still express structure: two people
 * with no edge are far apart even when everybody is nominally similar.
 */
function graphDistances(n: number, links: FieldLink[]): Float64Array {
  const adjacency: { to: number; len: number }[][] = Array.from(
    { length: n },
    () => [],
  );
  for (const { a, b, w } of links) {
    // Strong affinity (w -> 1) becomes a near-zero length; a barely-eligible
    // pair stays almost a full unit apart.
    const len = 1 - 0.95 * w;
    adjacency[a].push({ to: b, len });
    adjacency[b].push({ to: a, len });
  }

  const dist = new Float64Array(n * n).fill(Infinity);
  for (let source = 0; source < n; source += 1) {
    const d = dist.subarray(source * n, source * n + n);
    const done = new Uint8Array(n);
    d[source] = 0;
    // n is 265: a linear scan for the next node is faster than a heap and a
    // great deal easier to read.
    for (let step = 0; step < n; step += 1) {
      let best = -1;
      let bestD = Infinity;
      for (let i = 0; i < n; i += 1) {
        if (!done[i] && d[i] < bestD) {
          bestD = d[i];
          best = i;
        }
      }
      if (best < 0) break;
      done[best] = 1;
      for (const { to, len } of adjacency[best]) {
        const candidate = bestD + len;
        if (candidate < d[to]) d[to] = candidate;
      }
    }
  }

  // The one participant with no edge at all, and anything else unreachable,
  // sits at the far edge of the field rather than at infinity.
  let finite = 0;
  for (let i = 0; i < dist.length; i += 1) {
    if (dist[i] !== Infinity) finite = Math.max(finite, dist[i]);
  }
  const exile = finite * 1.35;
  for (let i = 0; i < dist.length; i += 1) {
    if (dist[i] === Infinity) dist[i] = exile;
  }
  return dist;
}

/**
 * Classical MDS for a starting configuration, then stress majorization
 * (SMACOF) to actually fit the distances. Deterministic throughout.
 */
export function stressLayout(n: number, links: FieldLink[]) {
  const dist = graphDistances(n, links);

  // Classical MDS: double-centre the squared distances, take the top two
  // eigenvectors by power iteration with deflation.
  const b = new Float64Array(n * n);
  const rowMean = new Float64Array(n);
  let grandMean = 0;
  for (let i = 0; i < n; i += 1) {
    let sum = 0;
    for (let j = 0; j < n; j += 1) sum += dist[i * n + j] ** 2;
    rowMean[i] = sum / n;
    grandMean += sum;
  }
  grandMean /= n * n;
  for (let i = 0; i < n; i += 1) {
    for (let j = 0; j < n; j += 1) {
      b[i * n + j] =
        -0.5 * (dist[i * n + j] ** 2 - rowMean[i] - rowMean[j] + grandMean);
    }
  }

  const random = mulberry32(SEED);
  const axes: Float64Array[] = [];
  const values: number[] = [];
  for (let axis = 0; axis < 2; axis += 1) {
    let v = new Float64Array(n);
    for (let i = 0; i < n; i += 1) v[i] = random() * 2 - 1;
    let value = 0;
    for (let step = 0; step < 220; step += 1) {
      const next = new Float64Array(n);
      for (let i = 0; i < n; i += 1) {
        let sum = 0;
        for (let j = 0; j < n; j += 1) sum += b[i * n + j] * v[j];
        next[i] = sum;
      }
      // Deflate the axes already taken so the second one is orthogonal.
      for (let a = 0; a < axes.length; a += 1) {
        let dot = 0;
        for (let i = 0; i < n; i += 1) dot += next[i] * axes[a][i];
        for (let i = 0; i < n; i += 1) next[i] -= dot * axes[a][i];
      }
      let norm = 0;
      for (let i = 0; i < n; i += 1) norm += next[i] * next[i];
      norm = Math.sqrt(norm);
      if (norm < 1e-12) break;
      for (let i = 0; i < n; i += 1) next[i] /= norm;
      value = norm;
      v = next;
    }
    axes.push(v);
    values.push(value);
  }

  const xs = new Float64Array(n);
  const zs = new Float64Array(n);
  const sx = Math.sqrt(Math.max(0, values[0]));
  const sz = Math.sqrt(Math.max(0, values[1]));
  for (let i = 0; i < n; i += 1) {
    xs[i] = axes[0][i] * sx;
    zs[i] = axes[1][i] * sz;
  }

  // SMACOF. Each pass moves every point to the weighted average of where its
  // neighbours would like it to be, which never increases the stress.
  const nx = new Float64Array(n);
  const nz = new Float64Array(n);
  for (let step = 0; step < 260; step += 1) {
    nx.fill(0);
    nz.fill(0);
    for (let i = 0; i < n; i += 1) {
      let wsum = 0;
      for (let j = 0; j < n; j += 1) {
        if (i === j) continue;
        const target = dist[i * n + j];
        // Weight by 1/d^2, the standard Sammon-style emphasis: local
        // structure is what the field is for, not the global silhouette.
        const weight = 1 / Math.max(1e-6, target * target);
        const dx = xs[i] - xs[j];
        const dz = zs[i] - zs[j];
        const d = Math.max(1e-9, Math.hypot(dx, dz));
        nx[i] += weight * (xs[j] + (target * dx) / d);
        nz[i] += weight * (zs[j] + (target * dz) / d);
        wsum += weight;
      }
      nx[i] /= wsum;
      nz[i] /= wsum;
    }
    xs.set(nx);
    zs.set(nz);
  }

  normalise(xs, zs);
  return { xs, zs, ...measure(xs, zs) };
}

function centre(xs: Float64Array, zs: Float64Array): void {
  const n = xs.length;
  let mx = 0;
  let mz = 0;
  for (let i = 0; i < n; i += 1) {
    mx += xs[i];
    mz += zs[i];
  }
  mx /= n;
  mz /= n;
  for (let i = 0; i < n; i += 1) {
    xs[i] -= mx;
    zs[i] -= mz;
  }
}

/* --------------------------------------------------------------------- api */

export function buildFieldLayout(corpus: Corpus): FieldLayout {
  const subjects = corpus.subjects;
  const n = subjects.length;
  const index = new Map(subjects.map((subject, i) => [subject.corpus_id, i]));

  const degree = new Int32Array(n);
  const links: FieldLink[] = [];
  for (const edge of corpus.edges) {
    const a = index.get(edge.source);
    const b = index.get(edge.target);
    if (a === undefined || b === undefined || a === b) continue;
    links.push({ a, b, w: weightFor(edge.similarity) });
    degree[a] += 1;
    degree[b] += 1;
  }

  // The affinity graph is close to a clique — 910 edges over 265 people, 43%
  // of them crossing cohorts, every similarity inside [0.85, 0.998]. A force
  // simulation on a graph that dense often settles into one undifferentiated
  // disc, so it is tried first and then measured, not trusted.
  let embedding = forceLayout(n, links);
  let method: FieldLayout["method"] = "force";
  if (embedding.spread < MIN_SPREAD || embedding.core > MAX_CORE) {
    embedding = stressLayout(n, links);
    method = "stress";
  }

  const confidences = subjects.map((s) => s.prediction?.mean_confidence ?? 0);
  const sorted = [...confidences].sort((a, b) => a - b);
  const min = sorted[0];
  const max = sorted[sorted.length - 1];
  const rankOf = new Map<number, number>();
  sorted.forEach((value, i) => {
    // Ties share the first rank they were assigned, so equal confidence is
    // equal height. n - 1 so the most confident person lands exactly at 1.
    if (!rankOf.has(value)) rankOf.set(value, i / Math.max(1, n - 1));
  });

  const points: FieldPoint[] = subjects.map((subject, i) => {
    const confidence = confidences[i];
    const rank = rankOf.get(confidence) ?? 0;
    return {
      corpusId: subject.corpus_id,
      subjectId: subject.subject_id,
      cohort: subject.cohort,
      emotion: subject.prediction?.dominant_emotion ?? "neutral",
      confidence,
      x: embedding.xs[i],
      z: embedding.zs[i],
      amplitude: elevationFor(confidence, rank, min, max),
      prominence: RANK_WEIGHT * rank + MAGNITUDE_WEIGHT * ((confidence - min) / Math.max(1e-9, max - min)),
      degree: degree[i],
    };
  });

  return {
    points,
    links,
    radius: embedding.radius,
    method,
    spread: embedding.spread,
    core: embedding.core,
  };
}
