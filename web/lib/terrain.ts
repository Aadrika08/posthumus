// The dither terrain.
//
// A jittered lattice of samples over the field. Each sample gets a height, a
// shade, and its own ordered-dither threshold. The threshold is baked from the
// sample's lattice cell — world space, not screen space — so the dither
// pattern is printed onto the terrain and rides with it under orbit instead of
// crawling across the screen the way a gl_FragCoord-keyed pattern would.
//
// Pure and deterministic: same participants in, same field out, every time.

import { FIELD_RADIUS, type FieldPoint } from "./layout.ts";
import { matrixFor } from "./dither.ts";

/** How far past the outermost participant the ground keeps going. */
export const TERRAIN_EXTENT = FIELD_RADIUS * 1.5;

// One constant kernel width for everybody. Confidence sets how *tall* a
// person's contribution is and never how *wide*: a confidence-scaled sigma
// would smear the eight confident outliers into soft mounds, when the whole
// silhouette depends on them staying sharp spurs on the rim.
const SIGMA = 10.5;
// Below 2 the kernel has a cusp at the centre and a heavy tail; at 2 it is a
// Gaussian, round-topped and quick to vanish. Just above 1 keeps peaks
// pointed while still letting neighbours merge into one mass.
const KERNEL_EXP = 1.25;
const CUTOFF = SIGMA * 3.5;

/**
 * The summed kernels are rescaled so the tallest point lands here. Without it
 * the peak height is an accident of how many people happen to overlap — 265
 * participants stack to nearly twice the field radius, which reads as a spike
 * rather than a landscape. Rescaling keeps every *relative* height honest
 * while fixing the aspect ratio of the composition.
 */
const TARGET_PEAK = 92;

const LIGHT: readonly [number, number, number] = [-0.5, 0.68, 0.54];

/* ------------------------------------------------------------------- noise */

function hash2(x: number, y: number): number {
  let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

function smooth(t: number): number {
  return t * t * (3 - 2 * t);
}

function vnoise(x: number, y: number): number {
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = smooth(x - ix);
  const fy = smooth(y - iy);
  const a = hash2(ix, iy);
  const b = hash2(ix + 1, iy);
  const c = hash2(ix, iy + 1);
  const d = hash2(ix + 1, iy + 1);
  return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy;
}

function fbm(x: number, y: number, octaves: number): number {
  let sum = 0;
  let amp = 0.5;
  let norm = 0;
  let fx = x;
  let fy = y;
  for (let i = 0; i < octaves; i += 1) {
    sum += amp * vnoise(fx, fy);
    norm += amp;
    amp *= 0.5;
    fx *= 2.03;
    fy *= 2.011;
  }
  return sum / norm;
}

/** Ridged multifractal: the creases that make a point cloud read as terrain. */
function ridged(x: number, y: number, octaves: number): number {
  let sum = 0;
  let amp = 0.5;
  let norm = 0;
  let fx = x;
  let fy = y;
  for (let i = 0; i < octaves; i += 1) {
    const n = 1 - Math.abs(vnoise(fx, fy) * 2 - 1);
    sum += amp * n * n;
    norm += amp;
    amp *= 0.5;
    fx *= 2.03;
    fy *= 2.011;
  }
  return sum / norm;
}

/* ------------------------------------------------------------------ buckets */

interface Buckets {
  cells: Int32Array[];
  side: number;
  size: number;
}

function bucketise(points: FieldPoint[]): Buckets {
  const size = CUTOFF;
  const side = Math.max(1, Math.ceil((TERRAIN_EXTENT * 2) / size));
  const lists: number[][] = Array.from({ length: side * side }, () => []);
  points.forEach((p, i) => {
    const cx = clampIndex(Math.floor((p.x + TERRAIN_EXTENT) / size), side);
    const cz = clampIndex(Math.floor((p.z + TERRAIN_EXTENT) / size), side);
    lists[cz * side + cx].push(i);
  });
  return { cells: lists.map((l) => Int32Array.from(l)), side, size };
}

function clampIndex(v: number, side: number): number {
  return v < 0 ? 0 : v >= side ? side - 1 : v;
}

/* ------------------------------------------------------------------- sample */

export interface TerrainSample {
  /** Summed participant kernels plus fractal relief, in world units. */
  height: number;
  /** Index of the closest participant, or -1 if the field is empty. */
  nearest: number;
}

export interface TerrainSampler {
  sampleAt(x: number, z: number): TerrainSample;
  /** Convenience for seating a participant on the surface they generated. */
  heightAt(x: number, z: number): number;
  /** The calibration factor applied to every height. */
  scale: number;
}

export function createSampler(points: FieldPoint[]): TerrainSampler {
  const buckets = bucketise(points);

  function accumulate(x: number, z: number): { height: number; nearest: number } {
    const cx = clampIndex(Math.floor((x + TERRAIN_EXTENT) / buckets.size), buckets.side);
    const cz = clampIndex(Math.floor((z + TERRAIN_EXTENT) / buckets.size), buckets.side);
    let height = 0;
    let nearest = -1;
    let nearestD = Infinity;
    for (let gz = cz - 1; gz <= cz + 1; gz += 1) {
      if (gz < 0 || gz >= buckets.side) continue;
      for (let gx = cx - 1; gx <= cx + 1; gx += 1) {
        if (gx < 0 || gx >= buckets.side) continue;
        for (const i of buckets.cells[gz * buckets.side + gx]) {
          const p = points[i];
          const d = Math.hypot(p.x - x, p.z - z);
          if (d < nearestD) {
            nearestD = d;
            nearest = i;
          }
          if (d > CUTOFF) continue;
          height += p.amplitude * Math.exp(-Math.pow(d / SIGMA, KERNEL_EXP));
        }
      }
    }
    return { height, nearest };
  }

  function relief(x: number, z: number, base: number): number {
    // Warp the mass with fractal noise rather than adding noise on top, so the
    // relief belongs to the mountain instead of dusting it evenly. Kept modest
    // on purpose: a heavier warp throws the surface normals in every
    // direction, and the baked lambert term collapses into noise.
    const warped = base * (1 + 0.26 * (fbm(x * 0.021, z * 0.021, 4) - 0.5) * 2);
    // Two crease layers. The coarse one carves the mass into ridges and
    // gullies; the fine one puts the striation down the flanks that makes a
    // point cloud read as eroded rock instead of as noise on a hill.
    const creases = ridged(x * 0.045, z * 0.045, 4) * base * 0.3;
    const striation = ridged(x * 0.16, z * 0.16, 3) * base * 0.075;
    // Barely anything outside the massif. A textured plain fills the frame
    // with ground and leaves no black for the mountain to stand in.
    const plain = 0.1 * fbm(x * 0.055, z * 0.055, 3);
    return Math.max(0, warped + creases + striation + plain);
  }

  // Calibrate once on a coarse pass so every consumer — the point buffer, the
  // participants seated on the surface, the affinity lines — shares one
  // vertical scale. Relative heights are untouched; only the overall aspect
  // ratio of the landscape is fixed.
  const PROBE = 150;
  let peak = 0;
  for (let i = 0; i < PROBE; i += 1) {
    for (let j = 0; j < PROBE; j += 1) {
      const x = -TERRAIN_EXTENT + ((i + 0.5) / PROBE) * TERRAIN_EXTENT * 2;
      const z = -TERRAIN_EXTENT + ((j + 0.5) / PROBE) * TERRAIN_EXTENT * 2;
      const h = relief(x, z, accumulate(x, z).height);
      if (h > peak) peak = h;
    }
  }
  const scale = TARGET_PEAK / Math.max(1e-6, peak);

  return {
    scale,
    sampleAt(x, z) {
      const { height, nearest } = accumulate(x, z);
      return { height: relief(x, z, height) * scale, nearest };
    },
    heightAt(x, z) {
      return relief(x, z, accumulate(x, z).height) * scale;
    },
  };
}

/* -------------------------------------------------------------------- build */

export interface TerrainField {
  /** xyz per sample. */
  positions: Float32Array;
  /** 0..~1.4 lightness before dithering. */
  shade: Float32Array;
  /** The sample's own ordered-dither threshold, 0..1. */
  dither: Float32Array;
  /** Stable 0..1 per sample, used for screen-space density thinning. */
  hash: Float32Array;
  count: number;
  cellSize: number;
  maxHeight: number;
  sampler: TerrainSampler;
}

/**
 * @param grid samples per side. 300 is ~90k points, one draw call.
 */
export function buildTerrain(points: FieldPoint[], grid: number): TerrainField {
  const sampler = createSampler(points);
  const cellSize = (TERRAIN_EXTENT * 2) / grid;
  const count = grid * grid;

  const positions = new Float32Array(count * 3);
  const shade = new Float32Array(count);
  const dither = new Float32Array(count);
  const hash = new Float32Array(count);
  const heights = new Float32Array(count);
  const xsOf = new Float32Array(count);
  const zsOf = new Float32Array(count);

  let maxHeight = 0;
  for (let iz = 0; iz < grid; iz += 1) {
    for (let ix = 0; ix < grid; ix += 1) {
      const i = iz * grid + ix;
      // Jitter inside the cell so the field reads as a stippled point cloud
      // and not as a visible rectangular grid.
      const jx = hash2(ix * 7 + 11, iz * 13 + 3) - 0.5;
      const jz = hash2(ix * 17 + 5, iz * 23 + 29) - 0.5;
      const x = -TERRAIN_EXTENT + (ix + 0.5 + jx * 0.9) * cellSize;
      const z = -TERRAIN_EXTENT + (iz + 0.5 + jz * 0.9) * cellSize;
      const { height, nearest } = sampler.sampleAt(x, z);
      xsOf[i] = x;
      zsOf[i] = z;
      heights[i] = height;
      if (height > maxHeight) maxHeight = height;

      // The dither threshold comes from the lattice cell, so it is fixed to
      // this patch of ground forever. The matrix is the cohort of whoever is
      // nearest, which gives the terrain the same four textures the archive
      // uses everywhere else.
      const matrix = matrixFor(nearest >= 0 ? points[nearest].cohort : "lonely");
      // Mostly ordered, with a stipple of noise mixed in. Pure 4x4 Bayer on a
      // lattice this regular resolves into long diagonal corduroy across the
      // open ground — legibly a dither matrix, but not a landscape. The noise
      // term breaks the diagonals while the ordered term keeps the texture
      // structured rather than dissolving it into white noise.
      const ordered = matrix[iz & 3][ix & 3] / 16;
      dither[i] = 0.72 * ordered + 0.28 * hash2(ix * 41 + 17, iz * 43 + 19);
      hash[i] = hash2(ix * 31 + 7, iz * 37 + 13);
    }
  }

  const eps = cellSize;
  for (let iz = 0; iz < grid; iz += 1) {
    for (let ix = 0; ix < grid; ix += 1) {
      const i = iz * grid + ix;
      const x = xsOf[i];
      const z = zsOf[i];
      const h = heights[i];

      positions[i * 3] = x;
      positions[i * 3 + 1] = h;
      positions[i * 3 + 2] = z;

      // Central differences on the sampled surface. Cheaper than resampling
      // and accurate enough for a lambert term that is baked once.
      const hx = ix > 0 && ix < grid - 1 ? heights[i + 1] - heights[i - 1] : 0;
      const hz =
        iz > 0 && iz < grid - 1 ? heights[i + grid] - heights[i - grid] : 0;
      let nx = -hx;
      let ny = 2 * eps;
      let nz = -hz;
      const len = Math.hypot(nx, ny, nz) || 1;
      nx /= len;
      ny /= len;
      nz /= len;

      const dot = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2];
      // Half-lambert. A hard max(0, dot) leaves the unlit face completely
      // dead, and the reference has marks on its shadow side too — just far
      // fewer of them.
      const lambert = 0.5 + 0.5 * dot;
      // Lit once from a fixed direction and baked into the buffer: the shading
      // does not swim as the camera orbits, which is what makes the field read
      // as something plotted rather than something rendered.
      let s = 0.1 + 1.25 * lambert * lambert;
      // Steep, with almost no floor: the plain outside the massif has to fall
      // away to scattered specks, or the whole frame fills with ground and
      // there is no black left for the mountain to stand in.
      const rise = Math.pow(Math.min(1, h / Math.max(1e-6, maxHeight)), 0.72);
      s *= 0.03 + 0.97 * rise;
      // Steep ground catches the light. This is what draws the creases and
      // gullies as bright threads running down the flanks, which is most of
      // what separates eroded rock from a dusting of noise on a mound.
      const slope = Math.hypot(hx, hz) / (2 * eps);
      s *= 1 + 0.6 * Math.min(1, slope * 0.85);
      // Fade the outer ring of ground to nothing. Without it the lit floor
      // runs to the edge of the lattice and reads as a receding plane under
      // the mountain — the exact thing that makes a heightfield look like a
      // demo. The mass has to sit in void, not on a carpet.
      const reach = Math.hypot(x, z) / TERRAIN_EXTENT;
      s *= 1 - smooth(Math.min(1, Math.max(0, (reach - 0.5) / 0.45)));
      s += (hash2(ix * 3 + 1, iz * 5 + 2) - 0.5) * 0.06;
      shade[i] = Math.max(0, Math.min(1.5, s));
    }
  }

  return { positions, shade, dither, hash, count, cellSize, maxHeight, sampler };
}
