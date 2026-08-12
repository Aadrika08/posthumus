# Building *Letters to the Thousand* from scratch

A knowledge-transfer document. It assumes you have the repository and nothing
else: no datasets, no model bundle, no corpus, no intuition about why any of the
numbers are what they are.

Read [`docs/manual.md`](manual.md) first if you want the artistic argument. This
document is the engineering one: what to build, in what order, what each stage is
allowed to assume, and where the traps are.

**Contents**

1. [What the system actually is](#1-what-the-system-actually-is)
2. [Repository map](#2-repository-map)
3. [Environment](#3-environment)
4. [Stage 1 — Datasets and rights](#4-stage-1--datasets-and-rights)
5. [The EEG models](#5-the-eeg-models)
6. [Stage 2 — Preprocessing](#6-stage-2--preprocessing)
7. [Stage 3 — Features and training](#7-stage-3--features-and-training)
8. [Stage 4 — Projection inference](#8-stage-4--projection-inference)
9. [Stage 5 — Corpus and affinity edges](#9-stage-5--corpus-and-affinity-edges)
10. [Stage 6 — Letter generation](#10-stage-6--letter-generation)
11. [Stage 7 — The web surface](#11-stage-7--the-web-surface)
12. [Invariants you must not break](#12-invariants-you-must-not-break)
13. [Verification](#13-verification)
14. [Where the bodies are buried](#14-where-the-bodies-are-buried)

---

## 1. What the system actually is

A deliberately weak emotion classifier is trained on one EEG dataset, then
pointed at 265 strangers from four *other* EEG datasets who were never doing
anything emotional. Whatever it guesses about each stranger becomes a letter
addressed to them, and a landscape you can walk around.

The whole project is an argument about machine overconfidence, so **the
engineering exists to keep the model honest, not to make it good**. Several
things that look like bugs are load-bearing:

| Looks wrong | Is deliberate |
|---|---|
| 0.198 accuracy on 9 classes (chance 0.111) | The weakness is the subject matter. Never "fix" it. |
| 92.5% of subjects below 0.35 confidence | Evidence that projection is unjustified. Surfaced, not hidden. |
| 22 of 265 letters fail QC and ship anyway | Flagged in the UI. Hiding them would be the dishonest move. |
| No colour anywhere in the web layer | A palette would imply the model can tell people apart. |
| `reviewed: false` on all 265 letters | No human has cleared them. The site says so on every page. |

The pipeline is a straight line. Each stage writes an artifact the next stage
consumes, and every stage is independently runnable:

```
datasets → preprocessing → features → model → inference
        → corpus (+edges) → letters → corpus merge → web
```

---

## 2. Repository map

```
pipeline/            Python. Everything up to and including the corpus.
  config/            The 14-channel target montage. One file, load-bearing.
  data/              Dataset registry, rights ledger, acquisition, release gate.
  preprocessing/     Per-dataset adapters + the shared signal contract.
  model/             Features, FACED labels, training, evaluation, drift.
  inference/         Frozen-bundle inference over projection cohorts.
  corpus/            Assembly, schema validation, affinity edges.
  metadata/          EDF/BDF header durations and provenance extraction.
  cli/               v04_close: the one command that builds the corpus.
  artifacts/         Machine-written evidence. Never hand-edit. See its README.
  model_bundle/      Trained model pickle. GITIGNORED — never committed.

letters/             LLM letter generation, QC, repair, manifests.
  prompts/           Prompt templates per cohort voice.
  inputs/            Privacy-minimised generation packets (committed).
  generated/         Draft letters (committed).
  manifest.jsonl     Full generation audit log.

web/                 Next.js 16 static export. The public surface.
  lib/               corpus, dither, layout, terrain (pure, testable).
  components/        Terrain (WebGL), FieldIndex, PortraitTile, chrome.
  app/               Routes. See §11.
  public/corpus.json The committed 265-subject preview corpus (1.5 MB).

docs/                Authored documentation. Nothing here is generated.
tests/               pytest, mirrors pipeline/ structure.
```

`docs/` is hand-written and `pipeline/artifacts/` is machine-written. Keep that
line clean: a directory called `docs` that a pipeline run can overwrite is a
trap, which is why the generated model card, label audit, bundle manifest and
domain diagnostics live under `artifacts/` instead.

**Gitignored and therefore absent on a fresh clone:** all raw EEG data
(`pipeline/data/raw/`), the trained model bundle, and QA evidence. Everything
needed to *rebuild* them is committed; the artifacts themselves are not,
because redistribution rights were never granted.

---

## 3. Environment

Python 3.13+ via [uv](https://docs.astral.sh/uv/), Node 24+ for the web layer.

```bash
uv sync                      # pipeline deps: mne, numpy, scipy, scikit-learn, jsonschema
cd web && npm ci             # web deps: next, react, three
```

Verify the checkout is sane before touching data — this runs in CI and needs no
datasets:

```bash
uv run ruff check .
uv run pytest -v
uv run python -m pipeline.data.gate_report
```

---

## 4. Stage 1 — Datasets and rights

`pipeline/data/datasets.toml` is the registry. Nine entries; **six are live, three
are not**, and the dead ones are kept deliberately so the reasons stay in the
repo rather than in someone's memory.

### Used in the shipped corpus

| Cohort | Source | Subjects | Task they were actually doing | Access |
|---|---|---|---|---|
| `counters` | [PhysioNet eegmat](https://physionet.org/content/eegmat/1.0.0/) | 36 | Mental arithmetic | public |
| `imaginers` | [PhysioNet eegmmidb](https://physionet.org/content/eegmmidb/1.0.0/) | 109 | Imagined limb movement | public |
| `listeners` | [OpenNeuro BCMI-MIdAS](https://openneuro.org/datasets/ds002722) | 21 | Listening to affective music | public |
| `lonely` | [OpenNeuro ds007827](https://openneuro.org/datasets/ds007827/versions/1.0.0) | 99 | Roving oddball / auditory attention | public |

**265 total.** Note that only `listeners` involves emotion at all, and even
there the emotion is in the *stimulus*, not a measured state. This is the point.

### Registered but not in the corpus

- `sleepers` (Sleep-EDF Expanded) and `watchers` (RSVP) — cleared and
  registered, never processed. Available if you want to extend.
- `recovered` — a Cuban-COVID dataset from the original roadmap. **The DOI 404s
  and Synapse reports the ID does not exist.** Kept as a tombstone.
- `deap` — see below.

### Rights

`pipeline/data/rights_ledger.toml` records per-dataset licence and
redistribution status. The gate refuses to pass if a dataset is processed
without a rights row. **No waveform data is ever redistributed** — not in the
corpus, not in the web bundle. `web/scripts/build-corpus.mjs` hard-fails if
`waveform_ref` or `provenance.source_recordings` leak into the preview.

```bash
uv run python -m pipeline.data.download listeners --jobs 8   # resume acquisition
uv run python -m pipeline.data.gate_report --release         # full operator gate
```

The strict gate must print `RELEASE READY: YES` before tagging.

---

## 5. The EEG models

This is the section most people will come for. There is exactly **one** model in
the shipped system, and a longer story about the ones that are not.

### 5.1 The shipped model — v0.3.0 FACED baseline

**Training data: FACED** ([Synapse
syn50614194](https://www.synapse.org/Synapse:syn50614194)) — Finer-grained
Affective Computing EEG Dataset. Account-gated; you need an authenticated
Synapse account and the official `Data.zip` + `Code.zip`. 123 subjects watched
emotional film clips across **nine emotion classes**:

```
amusement, inspiration, joy, tenderness, anger, fear, disgust, sadness, neutral
```

That ordering is locked (`pipeline/model/config.py:MODEL_EMOTION_ORDER`) — four
positive, four negative, then neutral. Do not reorder it; the corpus schema, the
web legend and the glyph map all depend on it.

**Architecture: balanced multinomial logistic regression.** That is the entire
model.

```python
make_pipeline(
    StandardScaler(),
    LogisticRegression(C=1.0, class_weight="balanced",
                       max_iter=1000, random_state=23, solver="lbfgs"),
)
```

No deep net, no CNN, no transformer. This is a defensible baseline for
70-dimensional DE features, and — more importantly — it is *legible*. You can
state exactly what it does in one sentence, which the project requires.

**Features: 70 differential-entropy values** = 14 channels × 5 frequency bands.
For a band-filtered Gaussian signal, differential entropy reduces to a log-variance:

```
DE = 0.5 · log(2πe · σ²)
```

Bands (`pipeline/model/features.py`), 4th-order Butterworth bandpass, zero-phase
via `sosfiltfilt`:

| Band | Hz |
|---|---|
| delta | 1–4 |
| theta | 4–8 |
| alpha | 8–14 |
| beta | 14–31 |
| gamma | 31–45 |

**Labels.** The single most delicate part. FACED emits event code `102` per
trial; the label is the **last 30 seconds before each `102` marker**, mapped
through the *official* `video2label()` function extracted from `Code.zip`.
`verify_official_code_zip()` refuses to proceed if that function is not found —
so the label mapping can never silently drift to a reimplementation.

**Validation: leave-one-subject-out**, 123 folds, 44,664 labelled epochs.
Subject-level splits, never epoch-level — epoch-level would leak adjacent
4-second windows from the same person across the split and inflate accuracy
badly.

| Metric | Value |
|---|---|
| Overall accuracy | **0.1983** |
| Balanced accuracy | 0.1959 |
| Macro F1 | 0.1884 |
| Expected calibration error | 0.0132 |
| Chance (9 classes) | 0.1111 |

**The model is barely above chance. This is the finding, not a failure.** A
sensitivity run excluding flagged subject `sub091` moves accuracy by less than
0.0001, so no single subject is carrying the result.

Full card, including projection limits and the rejected architectures:
[`docs/model-card.md`](model-card.md). Generated metrics:
`pipeline/artifacts/model-card-generated.md`.

**The bundle.** Training writes `pipeline/model_bundle/v0.3.0/model.pkl`
(gitignored) plus a *committed* manifest recording its SHA-256, feature count,
class order and dependency versions. Inference verifies the bundle against the
manifest before loading. Class order inside the pickle is scikit-learn's
alphabetical order; `predictions.py` remaps to `MODEL_EMOTION_ORDER` on the way
out, so the bundle's ordering is an internal detail that never reaches the corpus.

```bash
uv run python -m pipeline.model.train_faced \
  --raw-root pipeline/data/raw \
  --code-zip pipeline/data/raw/faced/Code.zip
```

### 5.2 Models and datasets considered and rejected

Recorded in full at
[`docs/decisions.md`](decisions.md).

- **DEAP** — the original cross-dataset validation target. Official QMUL host
  was unavailable during the 2026-06-30 audit; access needs a signed EULA and
  emailed credentials. **Deferred, not abandoned.** Also a weak ontology fit: it
  would require mapping 9 classes onto valence/arousal.
- **SEED-VII / SEED-V** (SJTU BCMI) — the *preferred* replacement track.
  Raw high-density EEG, categorical labels, 62-channel montage; SEED-VII has the
  closest class-space coverage to FACED of anything checked. Request-gated
  behind a licence application. **Blocked on the application, not on technique.**
  Note the published licence text names SEED/IV/VIG/V/GER/FRA but *not* SEED-VII
  — confirm terms before any rights `go`.
- **DREAMER / AMIGOS** — rejected. Emotiv-class 14-channel, but not *our* 14
  channels: C3/C4, P3/P4 and Fp1/Fp2 are not cleanly covered. Also DREAMER's
  Figshare page served a bot challenge and AMIGOS failed TLS verification during
  the audit.

**No cross-dataset accuracy has ever been measured.** The system has exactly one
validated number (0.1983, FACED-internal), and the projection cohorts are
explicitly labelled artistic projection rather than measurement. If you add a
second dataset, that claim changes and every disclosure string must be revisited.

### 5.3 Domain shift

`pipeline/model/domain_shift.py` quantifies how far each projection cohort sits
from FACED: per-feature two-sample KS tests plus a standardised mean-shift
`ood_score`. It needs a FACED feature reference, written on first training run.

The honest summary, per cohort, fraction below 0.35 mean confidence
([`pipeline/artifacts/domain-diagnostics.json`](../pipeline/artifacts/domain-diagnostics.json)):

| Cohort | low-confidence fraction |
|---|---:|
| Counters | 93.1% |
| Imaginers | 97.4% |
| Listeners | 74.0% |
| Lonely | 90.9% |

`listeners` is least out-of-distribution, which makes sense — it is the only
cohort where anyone was being shown emotional stimuli.

---

## 6. Stage 2 — Preprocessing

One frozen contract for every dataset, in `pipeline/preprocessing/config.py`.
Changing any of it invalidates the bundle and every downstream artifact.

| Setting | Value | Why |
|---|---|---|
| Target channels | 14 | The intersection across all cleared datasets |
| Bandpass | 0.5–45 Hz | Drift out, line noise out, gamma edge in |
| Resample | 128 Hz | Nyquist headroom over the 45 Hz band edge |
| Epoch | 4.0 s | 512 samples exactly |
| Overlap | 2.0 s | Doubles epoch count without new information |
| Reject | peak-to-peak > 1000 µV | Gross artifact only |
| Max dataset rejection | 20% | A cohort that loses more is not usable |
| Reference | common average | Cheapest defensible harmonisation |

The montage (`pipeline/config/target_channels.py`):

```
Fp1 Fp2 F3 F4 F7 F8 C3 C4 T7 T8 P3 P4 O1 O2
```

Every recording becomes a `[epochs, 14, 512]` float32 tensor in µV. The shape is
asserted; non-finite values raise.

**Adapters** (`pipeline/preprocessing/adapters.py`) absorb per-dataset mess —
channel naming (`T3/T4` → `T7/T8`), unit repair for FACED, BIDS
`channels.tsv` bad-channel reads for `lonely`, montage subsetting. This file is
where nearly all dataset-specific ugliness is deliberately quarantined. When you
add a dataset, you write an adapter and change nothing else.

**Subject identity, not recording identity.** `subject_id_for_recording` folds
multiple recordings into one person: counters `Subject00_1` and `Subject00_2` →
`Subject00`; imaginers `S001R01..S001R14` → `S001`. Getting this wrong inflates
the subject count and silently breaks the whole "265 people" claim.

```bash
uv run python -m pipeline.preprocessing.run counters \
  --raw-root pipeline/data/raw --report-root pipeline/qa_reports
```

---

## 7. Stage 3 — Features and training

Covered in §5.1. Ordering: preprocess FACED → label epochs against the official
video map → DE features → LOSO evaluation → refit on everything → write bundle +
model card + manifest.

`FEATURE_ORDER` is `channel:band`, channel-major. Both training and inference
assert the computed order matches the bundle's, so a montage edit cannot
silently permute features.

---

## 8. Stage 4 — Projection inference

Frozen bundle, four cohorts, no retraining and no fine-tuning.

```bash
uv run python -m pipeline.inference.run counters
uv run python -m pipeline.inference.diagnostics
```

Per subject, `build_prediction_record` produces:

- `distribution` — 9 floats summing to 1.0, mean of per-epoch softmax
- `dominant_emotion` — argmax of that distribution
- `mean_confidence` — mean of per-epoch max probability
- `highest_` / `lowest_confidence_moment` — with timestamp and recording ID
- `epoch_coverage` — retained and rejected counts

Multi-recording subjects are aggregated by **retained-epoch weighted average**,
so a subject with fourteen runs is not fourteen people and a long run counts more
than a short one.

Observed across the shipped 265: confidence **0.1957 min / 0.2552 median /
0.8261 max**, with **245 of 265 below 0.35**. Internalise that distribution —
it is why the web layer maps elevation nonlinearly (§11).

---

## 9. Stage 5 — Corpus and affinity edges

```bash
uv run python -m pipeline.cli.v04_close --with-edges
```

Produces a schema-v1.1 corpus validated against
`pipeline/corpus/schema/corpus-v1.schema.json`.

**Identity is `<cohort>/<subject_id>`.** Display IDs collide across datasets
(`sub-01` exists in both `listeners` and `lonely`), so every graph identity, edge
endpoint and URL uses the globally unique form. This bit people before; it is why
the field exists.

**Edges** (`pipeline/corpus/edges.py`, policy in
[`edge-policy.md`](edge-policy.md)): cosine similarity
between two subjects' 9-dimensional distributions, threshold **≥ 0.85**, at most
**5 kin** per subject, cross-cohort preferred on ties, degenerate and uniform
distributions skipped. Edge ID is `{low}--{high}` on lexically sorted corpus IDs.

Result: **910 edges over 265 nodes**, 264 connected, one isolated, similarity
range 0.850–0.998, 43% cross-cohort.

> **Read this before building anything on the edges.** Because cosine runs on a
> 9-simplex where `neutral` and `tenderness` dominate 153 of 265 subjects, the
> graph is close to a clique in disguise. The 0.85 threshold is the only thing
> holding it at 910 edges. Any layout, cluster or community algorithm you point
> at it must be validated against that, not assumed to work.

---

## 10. Stage 6 — Letter generation

One letter per subject, from **MiniMax M3** via **OpenCode 1.18.5**, reasoning
disabled (the task is constrained; reasoning added cost and drift).

```bash
uv run python -m letters.generate --prepare-inputs
uv run python -m letters.generate --all --model minimax/MiniMax-M3 \
  --workers 1 --timeout 60 --transport-retries 1 --delay 3
uv run python -m letters.qc
uv run python -m pipeline.corpus.letters --mode private-preview --require-all-generated
```

**Inputs are allowlisted, not free-form.** `letters/inputs.py` builds a
privacy-minimised packet per subject: dataset, task, duration, channel count,
predicted emotion, confidence, cohort. No waveform, no invented biography, no
name. The model cannot leak what it was never given.

**Cohort voices** live in `letters/prompts/`. Each cohort gets a distinct
register; `lonely` additionally requires a second human reader before any public
release.

**QC** (`letters/qc.py`) checks shape, factual consistency against the packet,
and corpus-wide originality (exact-span overlap between letters). Current state:
**243 clean, 22 flagged** — 8 shape/fact, 14 originality. Flagged drafts still
ship in the preview, carrying a visible "Held for editorial repair" warning.
Suppressing them would defeat the point.

`letters/manifest.jsonl` is the full audit log: model, prompt version, timing,
retries, hashes. Every draft carries a `text_sha256`.

---

## 11. Stage 7 — The web surface

Next.js 16 App Router, React 19, **static export** (`output: "export"`). No
server, no API routes, no ISR. The corpus is a build-time `import`, so every
page is prerendered — 285 routes, of which 265 are letters.

```
/                       The field. Fullscreen point-cloud terrain.
/about                  Method, ethics, limits, withdrawal, how to read the field.
/the-model              Model card + edge policy rendered from docs/.
/uncertain              The 245 below 0.35 confidence.
/random                 Client-side redirect to a random subject.
/[cohort]               counters | imaginers | listeners | lonely
/[cohort]/[id]          The letter. 265 of these.
/emotions/[emotion]     9 of these.
```

> `[cohort]` is a **root-level** dynamic segment, so any new top-level static
> route shares its namespace. Static wins in Next's matcher so it is safe today,
> but know it before adding `/manifesto`.

### The field

Three modules, all pure and unit-tested except the last:

- **`lib/dither.ts`** — the 1-bit system. Four 4×4 ordered-dither matrices (one
  per cohort, each a permutation of 0..15 so a given level inks the same number
  of cells whatever the texture), nine emotion glyphs, `levelFor(confidence)`.
- **`lib/layout.ts`** — where people stand. Embeds the affinity graph. A
  force-directed pass runs **first and is measured, not trusted**: on this
  near-clique it scores core 0.592 against a 0.55 threshold, so the gate falls
  through to a stress-majorised (SMACOF) embedding of graph-theoretic distances,
  seeded from classical MDS. Strong-affinity pairs end up 2.4× closer than weak
  ones — asserted in `tests/unit/field.test.ts`.
- **`lib/terrain.ts`** — the heightfield. Sums a narrow kernel per participant
  over a jittered lattice, adds fractal warp, coarse creases and fine striation.
- **`components/Terrain.tsx`** — Three.js. Three draw calls: terrain points,
  participant marks, affinity lines.

**Elevation is nonlinear on purpose.** With 92.5% of the corpus under 0.35, a
linear map renders a flat plain with eight spikes. The shipped map is

```
t = 0.6·rank(confidence) + 0.4·normalised(confidence)^0.35
elevation ∝ t^1.5
```

Monotone in confidence, so ordering is never falsified — only spacing is
stretched — and `/about` states the formula outright. **Confidence drives height
and prominence and never kernel width**; a confidence-scaled kernel would smear
the confident outliers into soft mounds, and they need to stay sharp.

The massif is emergent: ~200 overlapping narrow kernels in the crowded graph
core. The peripheral spurs are the confident outliers, which sit on the rim
because a peaked distribution is far from everyone in cosine space. *The most
confident readings are the loneliest ones* — that fell out of the data.

**Dither is world-space.** Each sample's threshold is baked from its lattice
cell, so the pattern is printed onto the terrain and rides with it under orbit
instead of crawling. The cost is aliasing at distance, paid for by hash-based
density thinning in the vertex shader. 72% ordered / 28% stipple, because pure
4×4 Bayer resolves into visible diagonal corduroy across open ground.

**Chrome belongs to the camera.** `render()` writes `--field-reveal` to the
document root each frame (quantised, so a still camera writes nothing); the
archive panel resolves as you pull back and dissolves as you push in.

**Accessibility is not optional here.** A canvas is one element to a screen
reader, so `FieldIndex` renders all 265 participants as real links, clipped but
focusable, revealed on `:focus-within`. Reduced motion drops the loop and the
damping, not the picture. No WebGL context → the whole field degrades to that
index.

```bash
cd web
npm run dev            # localhost:3000
npm run build          # prebuild validates corpus.json, exports to out/
npm run assert-routes  # post-build route + disclosure gate
```

---

## 12. Invariants you must not break

These are enforced by `web/scripts/build-corpus.mjs`,
`web/scripts/assert-routes.mjs` and the pytest suite. If you find yourself
disabling one, stop.

1. **Exactly 265 subjects**, schema `1.1.0`, corpus ID `<cohort>/<subject_id>`,
   no duplicates.
2. **No waveform material** reaches the web bundle. No `waveform_ref`, no
   `provenance.source_recordings`.
3. **Every letter page carries** "private preview", "generated", "unreviewed",
   "ai draft", "not participant testimony", and `hello@aadrikas.space`.
4. **Forbidden strings** on letter pages: "waveform", "forthcoming",
   "placeholder", "a letter will be written".
5. **`reviewed: false` and `publication_ready: false`** until a human clears
   them. All 265 need a primary read; all 99 `lonely` need a distinct second reader.
6. **The accuracy disclosure (0.198 vs 0.111 chance)** stays visible.
7. **Monochrome.** `--void` and `--ink` only. No hue anywhere.
8. **Determinism.** No `Math.random()` in the layout, no clock. The same person
   is always in the same place. (`app/random/page.tsx` is the one exception, and
   it is a navigation affordance, not data.)

---

## 13. Verification

```bash
# Python
uv run ruff check .
uv run pytest -v
uv run python -m pipeline.data.gate_report          # committed evidence gate
uv run python -m pipeline.data.gate_report --release # operator gate, needs local data

# Web
cd web
npm run test:unit      # 15 tests: layout, terrain, dither
npm run build
npm run assert-routes  # 265 letters + all index routes + disclosure strings
npm run test:e2e       # 38 tests, desktop + Pixel 7, axe-core accessibility
```

`npm run test:e2e` builds nothing — it serves `out/`, so **build first**. It
starts its own server on :4173 with `reuseExistingServer: false`, so kill
anything already on that port.

CI (`.github/workflows/ci.yml`) runs the Python suite, a 3-subject fixture-corpus
build, and the full web build + route assertions + Playwright.

---

## 14. Where the bodies are buried

Things that cost real time to discover.

- **The affinity graph is nearly a clique.** See §9. A force-directed layout
  collapses it into a blob; that is why `lib/layout.ts` measures its own output
  and falls back to stress majorisation.
- **Confidence has almost no dynamic range.** Real span is [0.196, 0.36] with
  eight outliers. Any linear visual mapping wastes the entire channel.
- **Display subject IDs collide across datasets.** Always use the corpus ID.
- **`joy` has exactly one member** and `neutral`+`tenderness` cover 153 of 265.
  Any per-emotion facet or scale is badly unbalanced by construction.
- **One participant has zero affinity edges** (`lonely/sub-37`). Any graph code
  must handle an isolated node; the layout exiles it to the rim on purpose and
  normalises scale on the 95th percentile radius so it cannot distort the field.
- **`/the-model` reads markdown from `../docs/` at build time.** The web
  build depends on the sibling `docs/` directory existing. It is not
  self-contained.
- **The FACED label mapping must come from the official `Code.zip`.**
  `verify_official_code_zip()` enforces this. Do not reimplement `video2label()`.
- **`year`, `institution`, `city`, `country` are `null` for every subject** —
  deliberately stripped for the privacy-cleared preview. Do not design anything
  around geography or date.
- **Playwright coordinates must derive from the viewport.** Hardcoded pixels fall
  outside the Pixel 7 frame and events silently miss the canvas.
- **`allowImportingTsExtensions` is on** so `lib/*.ts` can be imported by bare
  `node --test`. That is why testable lib modules use relative `./x.ts` imports
  rather than the `@/` alias.

---

## Contact

Takedown, correction and withdrawal requests: **hello@aadrikas.space**.
Every request is honoured before publication.
