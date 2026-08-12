# Posthumous

A digital archive of letters written to anonymous participants in open EEG
datasets, by a machine that cannot know them.

A deliberately weak emotion classifier is trained on one EEG dataset, then
pointed at **265 strangers** from four others who were never doing anything
emotional — mental arithmetic, imagined movement, listening to music, an
auditory oddball task. Whatever it guesses about each of them becomes a letter
addressed to a subject ID that cannot answer, and a landscape you can explore.

The classifier scores **0.198 accuracy against a nine-class chance baseline of
0.111**. That is not a defect being worked around. It is the subject.

> **Every letter is a generated AI draft that a human has read.** 243 are
> cleared for publication; the 22 carrying an automated finding are not, and say
> so on the page. None of it is participant testimony — the people written to
> are anonymous dataset contributors who never consented to any of this and
> cannot answer. Takedown and correction: **hello@aadrikas.space**.

## Start here

| If you want to… | Read |
|---|---|
| Rebuild the whole thing, or take over the project | **[`docs/build-from-scratch.md`](docs/build-from-scratch.md)** |
| Understand the artistic argument | [`docs/manual.md`](docs/manual.md) |
| Know what the model is and is not | [`docs/model-card.md`](docs/model-card.md) |
| Know which EEG datasets were used, and which were rejected | [`docs/decisions.md`](docs/decisions.md) · [build-from-scratch §5](docs/build-from-scratch.md#5-the-eeg-models) |
| See what shipped in each version | [`docs/version-history.md`](docs/version-history.md) |

## What is in the box

```
pipeline/   Python. Datasets → preprocessing → model → inference → corpus.
letters/    LLM letter generation (MiniMax M3 via OpenCode), QC, audit log.
web/        Next.js 16 static export. The public surface.
docs/       Manual, model cards, release gates, decisions.
tests/      pytest, mirroring pipeline/.
```

Raw EEG data and the trained model bundle are **gitignored and absent from a
fresh clone** — redistribution rights were never granted. Everything needed to
rebuild them is committed; the artifacts are not.

## The corpus

265 subjects across four projection cohorts, schema v1.1, committed at
`web/public/corpus.json`.

| Cohort | Source | Subjects | What they were actually doing |
|---|---|---:|---|
| Counters | PhysioNet eegmat | 36 | mental arithmetic |
| Imaginers | PhysioNet eegmmidb | 109 | imagined limb movement |
| Listeners | OpenNeuro BCMI-MIdAS | 21 | listening to affective music |
| Lonely | OpenNeuro ds007827 | 99 | auditory oddball |

Confidence runs 0.196 to 0.826, median 0.255 — **245 of 265 sit below 0.35**.
910 deterministic affinity edges, cosine ≥ 0.85 on the nine-dimensional
prediction distribution, at most five kin each.

Letter QC: **243 clean, 22 flagged** (8 shape/fact, 14 corpus-originality). All
265 have been read by a human — the 99 Lonely drafts by a distinct second reader
as the project commits. The 243 clean drafts are cleared for publication; the 22
flagged ones are reviewed but held, and ship carrying a visible repair warning.
Hiding them would defeat the point.

## Quickstart

```bash
uv sync                                       # Python 3.13+
uv run ruff check . && uv run pytest -v
uv run python -m pipeline.data.gate_report    # committed evidence gate, needs no data

cd web && npm ci
npm run dev                                   # localhost:3000
```

The web build consumes the committed corpus and hard-fails if it is absent,
untracked, malformed, or not exactly 265 subjects. A three-subject fake corpus
exists only behind `CORPUS_MODE=fixture`, tested separately in CI.

## Python pipeline

```bash
# Acquisition (public manifest-backed cohorts)
uv run python -m pipeline.data.download listeners --jobs 8
uv run python -m pipeline.data.gate_report --release   # operator gate; needs local datasets

# Preprocess a cohort. Writes ignored QA evidence; must end "<DATASET> QA: PASS".
uv run python -m pipeline.preprocessing.run counters \
  --raw-root pipeline/data/raw --report-root pipeline/qa_reports

# Train the FACED baseline (requires account-gated Data.zip + Code.zip)
uv run python -m pipeline.model.train_faced --raw-root pipeline/data/raw

# Frozen v0.3 inference over a projection cohort
uv run python -m pipeline.inference.run counters
uv run python -m pipeline.inference.diagnostics

# Assemble the 265-subject corpus, with deterministic kin edges
uv run python -m pipeline.cli.v04_close --with-edges
```

Preprocessing never persists tensors. The close-out CLI writes `corpus.json`,
`close-report.json`, and `edged-corpus.json` under
`pipeline/corpus/out/v0.4.0/`.

## Letters

```bash
uv run python -m letters.generate --prepare-inputs
uv run python -m letters.generate --all --model minimax/MiniMax-M3 \
  --workers 1 --timeout 60 --transport-retries 1 --delay 3
uv run python -m letters.qc
uv run python -m pipeline.corpus.letters --mode private-preview --require-all-generated

# Record completed human review in the corpus. Refuses unless the review queue
# shows a primary read for all 265, a distinct second read for every Lonely
# draft, and an approval hash matching the current text.
uv run python -m pipeline.corpus.letters --mode publication --require-all-generated
```

Generation inputs are allowlisted, not free-form: dataset, task, duration,
channel count, predicted emotion, confidence, cohort. No waveform, no invented
biography, no name. The model cannot leak what it was never given.

## Web

```bash
cd web
npm run build          # prerenders 285 routes
npm run assert-routes  # route + disclosure gate
npm run test:unit      # 15 tests: layout, terrain, dither
npm run test:e2e       # 38 tests, desktop + Pixel 7, axe-core
```

`test:e2e` serves `out/` — build first.

Routes: `/` (the field), `/about`, `/the-model`, `/uncertain`, `/random`,
`/{cohort}` ×4, `/{cohort}/{subject_id}` ×265, `/emotions/{emotion}` ×9.

The homepage is one fullscreen 1-bit point cloud built from the real corpus.
Position comes from an embedding of the affinity graph; elevation from a
nonlinear map of confidence; density from an ordered dither baked in world
space. There is no colour, because the model cannot tell these people apart.
`/about` states the elevation formula outright so the picture stays falsifiable.

## Documentation

Everything in `docs/` is hand-written. Everything in
[`pipeline/artifacts/`](pipeline/artifacts/) is machine-written and must not be
hand-edited — one of those files is verified by checksum at inference time.

| Document | What it covers |
|---|---|
| [`manual.md`](docs/manual.md) | The artistic argument, the statement, the lineage |
| [`build-from-scratch.md`](docs/build-from-scratch.md) | Full engineering handover: rebuild the project from nothing |
| [`model-card.md`](docs/model-card.md) | The classifier, its validation, its projection limits, its intended use |
| [`edge-policy.md`](docs/edge-policy.md) | How the archive decides two strangers are kin |
| [`decisions.md`](docs/decisions.md) | Datasets and architectures rejected, and why |
| [`version-history.md`](docs/version-history.md) | What shipped in v0.1 through v1.0, and what is unreleased |

## Ethics

Participants are anonymous contributors to open EEG datasets. They did not
write, review, or consent to any letter. No attempt is made to re-identify
anyone; no biography is invented beyond verified source metadata; every source
dataset is cited on its cohort and subject pages; no waveform material is
redistributed. `year`, `institution`, `city` and `country` are committed as
`null` on purpose.

Full commitments and the withdrawal process: [`/about`](web/app/about/page.tsx)
and [`docs/manual.md`](docs/manual.md).
