// Run with: npm run test:unit  (node --test, type stripping, no framework)
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  COHORTS,
  EMOTIONS,
  EMOTION_GLYPHS,
  glyphPath,
  isOn,
  levelFor,
  matrixFor,
  tilePath,
} from "../../lib/dither.ts";

// The load-bearing invariant: every cohort matrix is a permutation of 0..15,
// so a threshold of L inks exactly L cells of 16 whatever the texture is. If
// this breaks, the field silently starts lying about confidence.
test("each cohort matrix is a permutation of 0..15", () => {
  for (const cohort of COHORTS) {
    const values = matrixFor(cohort).flat().sort((a, b) => a - b);
    assert.deepEqual(values, [...Array(16).keys()], `${cohort} is not a permutation`);
  }
});

test("ink level inks exactly that many cells of every 16", () => {
  for (const cohort of COHORTS) {
    const matrix = matrixFor(cohort);
    for (let level = 0; level <= 16; level += 1) {
      let on = 0;
      for (let y = 0; y < 4; y += 1) {
        for (let x = 0; x < 4; x += 1) {
          if (isOn(x, y, level, matrix)) on += 1;
        }
      }
      assert.equal(on, level, `${cohort} inked ${on} cells at level ${level}`);
    }
  }
});

test("isOn tiles beyond the 4x4 window, including negative coordinates", () => {
  const matrix = matrixFor("lonely");
  for (const level of [1, 5, 11, 16]) {
    assert.equal(isOn(0, 0, level, matrix), isOn(4, 8, level, matrix));
    assert.equal(isOn(0, 0, level, matrix), isOn(-4, -8, level, matrix));
    assert.equal(isOn(1, 2, level, matrix), isOn(-3, -2, level, matrix));
  }
});

test("nobody in the corpus vanishes and nobody overflows", () => {
  // The committed corpus spans 0.196..0.826 mean confidence.
  assert.equal(levelFor(0.196), 3);
  assert.equal(levelFor(0.826), 13);
  assert.equal(levelFor(0), 1, "a zero-confidence participant still gets a mark");
  assert.equal(levelFor(1), 16);
  assert.equal(levelFor(2), 16);
});

test("every emotion in the locked vocabulary has a glyph", () => {
  for (const emotion of EMOTIONS) {
    assert.ok(EMOTION_GLYPHS[emotion], `${emotion} has no glyph`);
    assert.ok(glyphPath(EMOTION_GLYPHS[emotion], 0, 0, 1).startsWith("M"));
  }
  assert.equal(Object.keys(EMOTION_GLYPHS).length, EMOTIONS.length);
});

test("a tile draws one glyph per inked cell", () => {
  const grid = 16;
  const d = tilePath({
    cohort: "counters",
    emotion: "anger", // cross: two strokes per glyph
    confidence: 0.5, // level 8 -> half the cells
    grid,
    cell: 4,
  });
  const strokes = d.match(/M/g)?.length ?? 0;
  assert.equal(strokes, (grid * grid * 8) / 16 * 2);
});
