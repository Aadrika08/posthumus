# Project TODO

Last updated: 2026-08-12

## Active private-preview release

- [x] Preserve the weak FACED model disclosure (0.1983 accuracy).
- [x] Carry EDF/BDF-header durations and recording IDs into corpus provenance.
- [x] Give every subject a globally unique `<cohort>/<subject_id>` corpus ID.
- [x] Rebuild deterministic edges against global IDs and validate edge/kin
  consistency.
- [x] Remove uncleared synthetic/derived waveform material from the web surface.
- [x] Implement OpenCode `1.18.5` + `minimax/MiniMax-M3` generation with the
  no-reasoning variant, checkpointing, retries, one repair pass, and audit
  records.
- [x] Implement deterministic input allowlists, letter QC, corpus-similarity
  checks, sanitized preview merge, and a locked publication path.
- [x] Add persistent generated/unreviewed/AI/not-testimony disclosure and
  `hello@aadrikas.space`.
- [x] Make reduced motion real and provide keyboard navigation.
- [x] Separate explicit fake-fixture CI from the committed 265-subject preview.
- [x] Generate all 265 drafts and record automated QC for every exact hash
  (243 clear; 22 explicitly queued for human repair).
- [x] Merge and commit the sanitized `web/public/corpus.json`.
- [x] Build all routes, run the release gate, and create the hashed local
  private-preview bundle.
- [x] Record final corpus/build hashes in
  `docs/version-history.md`.

## Since the preview (2026-08, unreleased)

- [x] Redraw `/` as a fullscreen dither terrain built from the real corpus:
  affinity-graph embedding for position (`web/lib/layout.ts`), nonlinear
  confidence mapping for elevation (`web/lib/terrain.ts`), world-space ordered
  dither and three draw calls (`web/components/Terrain.tsx`).
- [x] Move all homepage explanation to `/about`, including a plain statement of
  the elevation formula so the picture stays falsifiable.
- [x] Tie the archive chrome to the camera: the panel resolves on zoom-out and
  dissolves on zoom-in, driven by a per-frame custom property.
- [x] Degrade to the keyboard-navigable participant index when no WebGL context
  is available, instead of throwing.
- [x] Cover the new layer with tests: 15 unit (layout, terrain, dither) and 38
  end-to-end across desktop and mobile, including axe-core.
- [x] Consolidate `docs/releases/` and `docs/superpowers/` into six authored
  documents; move generated evidence to `pipeline/artifacts/`.
- [x] Correct the unsupported claim that SVM and shallow MLP were explicitly
  discarded; the real rejections were EEGNet/neural and SEED-first.
- [ ] Tag the terrain redesign. It is user-facing with no data or model impact,
  which suggests `v1.1.0` at the next preview cut.
- [ ] Repoint or retire the two dangling `docs/releases/` references in
  `plans/three-day-project-completion/plan.mdx` (lines 116, 283).

## External / post-preview work

- [x] Configure and push the GitHub remote. Done; PRs #1 and #2 merged to
  `main`.
- Hosting-level access control is not available locally. Until hosting is
  configured, distribute only the hashed local preview bundle through an
  access-controlled channel.
## Human review

- [x] Primary read of all 265 drafts. Recorded 2026-08-12 in
  `letters/review/queue.csv` (`primary_reviewer`, `review_status`).
- [x] Disposition of the 22 `needs-human` drafts: **approved as-is, no text
  edited.** Their `text_sha256` values and prior QC evidence therefore remain
  valid, and their QC findings stay visible in the corpus and on the page.
- [ ] **Distinct second reader for the 99 Lonely drafts.** Still outstanding —
  those rows are `primary-reviewed`, not `reviewed`, and `secondary_reviewer`
  is empty. The project commits to a second reader who is not the primary.
- [ ] Bind approvals to the corpus. `corpus.json` still carries
  `reviewed: false` and `publication_ready: false` for all 265, which is
  correct until the second read lands. Flipping it also means relaxing
  `web/scripts/build-corpus.mjs` (hard-fails unless both are false) and
  `web/scripts/assert-routes.mjs` (requires the word "unreviewed" on every
  subject page), plus rewriting the per-page disclosure copy.

> **Hazard.** `letters/review/queue.csv` is *generated* by
> `pipeline/corpus/letters.py`, which hardcodes `review_status: "unreviewed"`
> and empty reviewer fields. Re-running `python -m pipeline.corpus.letters`
> will erase the review record above. Either back the file up first, or teach
> the merge to preserve existing review columns before running it again.

- Public deployment remains locked until the second read, final QC, takedown
  workflow verification, and explicit owner authorization are complete.
- Independent SEED/DEAP replacement validation remains deferred pending access
  and rights clearance.
