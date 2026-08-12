# Version history

What shipped in each version, and what of it still stands.

This replaces the former `docs/releases/` directory. Each entry records the date,
what was actually delivered, and — where it matters — what later work
superseded. Generated evidence referenced below now lives in
[`pipeline/artifacts/`](../pipeline/artifacts/).

Tagged in git: `v0.1.0`, `v0.3.0`. Later versions were released without tags.

---

## v0.1.0 — Foundation

**2026-06-23.** Tagged.

The software contract, before any signal processing.

- Python + Next.js monorepo with lockfiles and CI.
- Corpus JSON schema plus structural and semantic validators.
- A three-subject fake corpus rendered end to end through the static site, so
  the web layer could be built before real data existed.
- Final rights decisions for all nine registered sources.
- Participant, channel, sampling-rate, reference, montage, units and quality
  inventory for every source.
- The explicit 14-channel mapping rule, with a binding maximum of two
  interpolated target channels.
- Manifest-backed SHA-256 verification for PhysioNet and OpenNeuro acquisition.
- **Two separate gates**, which is the decision that aged best: a *committed
  evidence* gate that runs in CI without any dataset, and an *operator* gate
  that requires the local, un-redistributable data. CI can therefore verify the
  contract without ever holding the corpus.

All six publicly downloadable datasets were acquired and checksum-verified.
Three were then rejected — two on scientific grounds after acquisition, one as
unretrievable. See [`decisions.md`](decisions.md).

Eligible after this gate: Counters (36), Imaginers (109), Lonely (99),
Listeners (21). **265 participants**, a number that has not changed since.

---

## DEAP deferral

**2026-06-30.** Not a release; a decision that shaped everything after it.

DEAP was the original cross-dataset validation target and was dropped as a
release blocker. Its official host was unavailable during the audit and access
requires a signed EULA with emailed credentials. SEED-VII and SEED-V were named
as the preferred replacement track.

The consequence is permanent and is disclosed everywhere: **the model has never
been validated against a second dataset.** Full reasoning in
[`decisions.md`](decisions.md).

---

## v0.2.0 — Preprocessing

**2026-06-30.**

One frozen signal contract for every dataset, applied to FACED plus the four
eligible projection cohorts.

| Setting | Value |
|---|---|
| Target channels | `Fp1 Fp2 F3 F4 F7 F8 C3 C4 T7 T8 P3 P4 O1 O2` |
| Reference | common average |
| Bandpass | 0.5 – 45 Hz |
| Resample | 128 Hz |
| Epoch | 4.0 s, 2.0 s overlap |
| Rejection | peak-to-peak > 1000 µV |
| Output | `[epochs, 14, 512]`, float32, µV |

Per-dataset mess — channel aliases such as `T3/T4` → `T7/T8`, FACED unit repair,
BIDS bad-channel reads — was quarantined into adapters rather than allowed into
the shared path. That structure still holds: adding a dataset means writing an
adapter and changing nothing else.

QA reports are ignored local artifacts under `pipeline/qa_reports/`; a cohort
must finish with `<DATASET> QA: PASS`.

---

## v0.3.0 — The model

**2026-07-03 / 07-04.** Tagged.

The FACED baseline, and the number the whole project rests on.

- 70 differential-entropy features, 14 channels × 5 bands.
- Balanced multinomial logistic regression, `C=1.0`, seed 23.
- Leave-one-subject-out over **123 subjects**, **44,664 labelled epochs**.
- **Overall accuracy 0.1983** against a nine-class chance baseline of 0.1111.
- Labels taken from the last 30 s before each `102` marker via the official
  `video2label()`, with the archive verified before training will run.
- Sensitivity run excluding flagged subject `sub091`: no material change.
- Local model bundle plus a committed manifest recording its SHA-256, feature
  count, class order and dependency versions.

Neural models were considered and deferred at this stage; see
[`model-card.md`](model-card.md).

Everything downstream uses this bundle frozen. It has never been retrained.

---

## v0.4.0 — Projection and corpus

**2026-07-04.**

The frozen bundle pointed at people it was never trained on.

- Inference across all four cohorts: **2,036 recording-level prediction
  records**.
- Cohort-level domain diagnostics — mean confidence, low-confidence fraction,
  dominant-emotion counts, retained/rejected epoch totals — plus per-feature KS
  drift and an OOD score.
- Metadata extraction and subject assembly producing a **265-subject
  schema-valid corpus**.
- Model card v2 recording the projection-domain limits, now folded into
  [`model-card.md`](model-card.md).

Multi-recording subjects are aggregated by retained-epoch weighted averaging, so
a participant with fourteen runs is one person and a long run counts for more
than a short one. Recording durations come from EDF/BDF headers rather than
being inferred.

Deferred to v0.5: batch-runner resumability. The behaviour is single-shot and
reproducible, which was judged sufficient.

---

## v0.5 — Edges

**2026-07-04.**

Deterministic kinship between strangers: cosine similarity ≥ 0.85 on the
nine-dimensional prediction distributions, at most five kin per subject, no
quota filling, cross-cohort preferred on ties.

**910 edges** across 264 of 265 subjects. One participant has none, and the
archive says so rather than inventing one.

This version also introduced the globally unique `<cohort>/<subject_id>`
identity, because raw subject IDs collide across datasets — `sub-01` exists in
both Listeners and Lonely. Full policy in [`edge-policy.md`](edge-policy.md).

---

## v0.7.0 — Web surface

**2026-07.**

The static export reached its full route set: home, `/the-model`, `/about`,
`/random`, `/uncertain`, nine emotion pages, four cohort listings and 265
participant pages. **285 prerendered routes**, asserted by a post-build gate
that also greps every letter page for its required disclosure strings and for
forbidden placeholder language.

Descriptions in the original v0.7 record of waveform placeholders and fixed
3–5-kin lists were superseded by v1.0.0: waveform material is omitted pending
clearance, and kin lists carry only threshold-clearing neighbours.

---

## v1.0.0 — Private preview

**2026-07-26.**

265 letters, and the disclosure architecture around them.

- Generated with **MiniMax M3** through **OpenCode 1.18.5**, reasoning disabled,
  agent `general`. 530 successful generation/repair calls, 828 manifest rows,
  2.43 M input tokens, 310 K output tokens, USD 1.32 in provider cost.
- Inputs are allowlisted privacy-minimised packets — dataset, task, duration,
  channel count, predicted emotion, confidence, cohort. No waveform, no invented
  biography, no name.
- Automated QC: **243 drafts clean, 22 flagged** — 8 with individual shape or
  fact findings, 14 with exact normalised 12-word reuse. No pair exceeds the
  five-gram Jaccard threshold.
- Flagged drafts **ship visibly flagged** rather than being withheld. The
  exception metadata is not a waiver.
- Corpus schema 1.1.0, 265 globally identified subjects, 910 edges, and no
  waveform references, source recording paths, provider session IDs, reviewer
  identities or local filesystem paths.
- Persistent generated / unreviewed / not-testimony disclosure on every page,
  plus the takedown contact.
- `letters/manifest.jsonl` retained as an append-only ledger, including failed
  transport attempts.

**The human release gate remains open.** No draft is publication-ready. Every
draft needs a primary read; every Lonely draft needs a distinct second read. Any
text edit changes the hash and invalidates prior QC evidence.

---

## Unreleased — Review bound to the corpus

**2026-08-12.**

The human review the private preview left open is complete and recorded.

- All 265 drafts read by a primary reviewer; all 99 Lonely drafts read by a
  **distinct second reader**, as the project commits.
- The 22 drafts with automated findings were approved **as-is, no text edited**,
  so every `text_sha256` is unchanged and the QC evidence bound to those hashes
  still holds.
- `pipeline/corpus/letters.py` had a `publication` mode that was an
  unconditional lock. It is now a real gate: it reads the review queue and
  refuses unless every subject has a primary reviewer, every Lonely subject has
  a distinct secondary, and each approval's hash still matches the draft. A
  stale approval attached to text that has since changed cannot unlock it.
- The corpus now records **265 `reviewed: true`** (166 `curated`, 99
  `double-read`) and **243 `publication_ready: true`**. The 22 flagged drafts
  are reviewed but not cleared, and keep their repair warning. A human read is
  not a QC waiver, and `build-corpus.mjs` now enforces that mechanically:
  `publication_ready` requires a passing check.
- The word "unreviewed" is gone from the site, because it is no longer true.
  Letter pages now state which of the two states they are in.

Reviewer identity stays out of the corpus and lives only in
`letters/review/queue.csv`. Nothing is deployed: `status` remains
`curated`/`double-read` rather than `published`.

## Unreleased — The field

**2026-08.** Untagged.

The homepage stopped being a landing page and became the data.

Previously `/` was a boxed canvas above four prose sections, and its layout
encoded nothing — participants sat on a phyllotaxis spiral indexed by cohort, so
the affinity edges drawn between them were geometrically meaningless.

- `web/lib/layout.ts` — positions all 265 people by embedding the affinity
  graph. A force-directed pass runs first and is *measured*: on this near-clique
  it collapses, so the gate falls through to a stress-majorised embedding of
  graph-theoretic distances. Strong-affinity pairs end up 2.4× closer than weak
  ones.
- `web/lib/terrain.ts` — a heightfield summing one narrow kernel per
  participant. Confidence sets amplitude and prominence, never kernel width.
  Elevation is nonlinear because 92.5% of the corpus sits below 0.35 confidence
  and a linear map renders a flat plain with eight spikes; the mapping is
  monotone and `/about` states it outright.
- `web/components/Terrain.tsx` — Three.js, three draw calls, ordered dither
  baked in world space so the pattern rides with the terrain instead of crawling
  across the screen.
- Camera-driven chrome: the archive panel resolves as the camera pulls back and
  dissolves as it pushes in.
- Degrades to a keyboard-navigable participant index when WebGL is unavailable.

Test coverage moved with it: 15 unit tests over layout, terrain and dither; 38
end-to-end tests across desktop and mobile including axe-core accessibility.

**This work is untagged.** It is a user-facing change of the entry page with no
data or model impact, which suggests `v1.1.0` whenever the private preview is
next cut.
