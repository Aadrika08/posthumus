import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

import {
  FIELD_RADIUS,
  buildFieldLayout,
  elevationFor,
  weightFor,
} from "../../lib/layout.ts";
import { TERRAIN_EXTENT, buildTerrain, createSampler } from "../../lib/terrain.ts";

const corpus = JSON.parse(
  readFileSync(join(import.meta.dirname, "../../public/corpus.json"), "utf8"),
);

// One layout for the whole file: building it twice is the point of exactly one
// test below, and everywhere else it is just slow.
const layout = buildFieldLayout(corpus);

test("the layout is deterministic", () => {
  const again = buildFieldLayout(corpus);
  assert.equal(again.method, layout.method);
  for (let i = 0; i < layout.points.length; i += 1) {
    assert.equal(again.points[i].corpusId, layout.points[i].corpusId);
    assert.equal(again.points[i].x, layout.points[i].x);
    assert.equal(again.points[i].z, layout.points[i].z);
    assert.equal(again.points[i].amplitude, layout.points[i].amplitude);
  }
});

test("every participant is placed, inside the field, exactly once", () => {
  assert.equal(layout.points.length, corpus.subjects.length);
  assert.equal(new Set(layout.points.map((p) => p.corpusId)).size, layout.points.length);
  for (const p of layout.points) {
    assert.ok(Number.isFinite(p.x) && Number.isFinite(p.z), `${p.corpusId} is not placed`);
    // normalise() clamps the rim at 1.25R, so nobody may sit beyond it.
    assert.ok(Math.hypot(p.x, p.z) <= FIELD_RADIUS * 1.25 + 1e-6, `${p.corpusId} left the field`);
  }
});

test("the chosen embedding is not a blob", () => {
  assert.ok(layout.spread >= 0.026, `spread collapsed to ${layout.spread}`);
  assert.ok(layout.core <= 0.55, `core packed to ${layout.core}`);
});

test("stronger affinities end up closer together", () => {
  // The whole claim of the layout in one number. If this inverts, position
  // stopped meaning anything and the field is decoration.
  const mean = (subset: typeof layout.links) =>
    subset.reduce((sum, l) => {
      const a = layout.points[l.a];
      const b = layout.points[l.b];
      return sum + Math.hypot(a.x - b.x, a.z - b.z);
    }, 0) / Math.max(1, subset.length);

  const strong = layout.links.filter((l) => l.w > 0.6);
  const weak = layout.links.filter((l) => l.w < 0.15);
  assert.ok(strong.length > 0 && weak.length > 0, "no contrast in the edge set");
  assert.ok(mean(strong) < mean(weak), `strong ${mean(strong)} !< weak ${mean(weak)}`);
});

test("elevation is monotone in confidence and never negative", () => {
  const sorted = [...layout.points].sort((a, b) => a.confidence - b.confidence);
  for (let i = 1; i < sorted.length; i += 1) {
    assert.ok(
      sorted[i].amplitude >= sorted[i - 1].amplitude - 1e-9,
      `${sorted[i].corpusId} is more confident than ${sorted[i - 1].corpusId} but lower`,
    );
  }
  assert.ok(sorted[0].amplitude >= 0);
});

test("the elevation map stretches the crowd without reordering it", () => {
  // 92.5% of this corpus sits under 0.35. A linear map would put the median
  // person at 4% of the peak; the point of the nonlinear one is that it does
  // not, while still keeping every comparison truthful.
  const min = 0.196;
  const max = 0.826;
  const linear = (0.255 - min) / (max - min);
  const mapped = elevationFor(0.255, 0.5, min, max) / elevationFor(max, 1, min, max);
  assert.ok(mapped > linear * 3, `median only reached ${mapped} against linear ${linear}`);
  assert.ok(mapped < 1);
});

test("similarity is rescaled across the eligible range", () => {
  // Everything at or below the 0.85 eligibility floor carries no pull, and the
  // top of the observed range carries essentially all of it.
  assert.equal(weightFor(0.85), 0);
  assert.equal(weightFor(0.5), 0);
  assert.ok(weightFor(0.998) > 0.9);
  assert.ok(weightFor(0.9) < weightFor(0.95));
});

test("the terrain seats every participant on its own surface", () => {
  const sampler = createSampler(layout.points);
  for (const p of layout.points) {
    const h = sampler.heightAt(p.x, p.z);
    assert.ok(Number.isFinite(h) && h >= 0, `${p.corpusId} has no ground under it`);
    assert.ok(Math.abs(p.x) <= TERRAIN_EXTENT && Math.abs(p.z) <= TERRAIN_EXTENT);
  }
});

test("the terrain buffers are complete and dithered in world space", () => {
  const grid = 48;
  const field = buildTerrain(layout.points, grid);
  assert.equal(field.count, grid * grid);
  assert.equal(field.positions.length, grid * grid * 3);

  for (let i = 0; i < field.count; i += 1) {
    assert.ok(Number.isFinite(field.positions[i * 3 + 1]));
    assert.ok(field.shade[i] >= 0 && field.shade[i] <= 1.5);
    assert.ok(field.dither[i] >= 0 && field.dither[i] < 1);
  }

  // Same lattice in, same thresholds out. This is what stops the dither from
  // crawling across the screen when the camera moves.
  const again = buildTerrain(layout.points, grid);
  assert.deepEqual(Array.from(again.dither), Array.from(field.dither));
  assert.deepEqual(Array.from(again.positions), Array.from(field.positions));
});
