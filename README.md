# Letters to the Thousand

Digital archive of letters to anonymous EEG-dataset participants.

The current work is a **private, unreviewed preview** of 265 AI-generated
letters across four projection cohorts (Counters, Imaginers, Lonely,
Listeners). The Python pipeline now uses globally unique
`<cohort>/<subject_id>` identities, source-header recording durations, a weak
FACED classifier disclosed at 0.1983 accuracy, deterministic kin edges, a
Minimax M3/OpenCode letter factory, automated editorial QC, and a sanitized
schema-v1.1 preview corpus. Human curation has not happened; no generated draft
is publication-ready or participant testimony.

## Python pipeline

```bash
# Committed schema/evidence gate (runs in CI)
uv run python -m pipeline.data.gate_report

# Full operator release gate (requires ignored local datasets)
uv run python -m pipeline.data.gate_report --release

# Resume a public manifest-backed acquisition
uv run python -m pipeline.data.download listeners --jobs 8

# Process a projection cohort (writes ignored QA evidence)
uv run python -m pipeline.preprocessing.run counters \
  --raw-root pipeline/data/raw \
  --report-root pipeline/qa_reports

# Run frozen v0.3 inference on a cohort and emit its prediction JSON
uv run python -m pipeline.inference.run counters

# Aggregate per-cohort confidence / distribution diagnostics
uv run python -m pipeline.inference.diagnostics

# Assemble the schema-valid 265-subject corpus (v0.4 close-out)
uv run python -m pipeline.cli.v04_close

# Same, plus the v0.5 constellation edges + per-subject kin lists
uv run python -m pipeline.cli.v04_close --with-edges

# Build source-backed, privacy-minimised generation packets
uv run python -m letters.generate --prepare-inputs

# Generate/resume all drafts through OpenCode + MiniMax M3
uv run python -m letters.generate --all --model minimax/MiniMax-M3 \
  --workers 1 --timeout 60 --transport-retries 1 --delay 3

# Re-run individual and corpus-wide automated QC
uv run python -m letters.qc

# Merge all drafts into the sanitized review corpus; failed QC stays flagged
uv run python -m pipeline.corpus.letters \
  --mode private-preview --require-all-generated
```

The current review queue contains 243 drafts with no automated findings and 22
that need human attention: eight individual shape/fact exceptions and fourteen
corpus-originality exceptions. These flags are visible in the private preview.
They do not authorize publication; the publication merge remains locked.

The preprocessing commands do not persist tensors. They write ignored
`pipeline/qa_reports/<dataset>/dataset-qa.json` reports and must finish with
`<DATASET> QA: PASS`.

The v0.4 close-out CLI writes:
- `pipeline/corpus/out/v0.4.0/corpus.json` (265 subjects; local generated input)
- `pipeline/corpus/out/v0.4.0/close-report.json` (machine-readable summary)
- `pipeline/corpus/out/v0.4.0/edged-corpus.json` (with `--with-edges`; local,
  includes deterministic cosine edges and per-subject top-kin lists).

Prediction artifacts now retain recording duration and checksum evidence from
EDF/BDF headers. Corpus duration is the sum of those source durations; it is no
longer inferred from confidence-moment timestamps. Aggregated high/low moments
also retain their source recording ID.

## Web

```bash
cd web
npm ci
npm run build           # prerenders 1 home + 4 cohort pages + 265 letter pages + /the-model
npm run assert-routes   # asserts the prerendered static routes against the corpus
```

The web build consumes the committed `web/public/corpus.json`. Preview builds
fail if it is absent, untracked, malformed, or not exactly 265 subjects. The
three-subject fake corpus is available only through explicit
`CORPUS_MODE=fixture`; CI tests that fixture separately.

The prerendered output:
- `/` — the constellation (265 globally unique nodes; reduced-motion visitors
  receive a static keyboard-accessible participant navigator).
- `/{cohort}` — per-cohort listing with citation block (4 routes).
- `/{cohort}/{subject_id}` — generated-draft page with persistent
  AI/unreviewed/not-testimony disclosure and takedown contact (265 routes).
- `/the-model` — public model card rendered from
  `docs/releases/v0.{3.0-model-card, 4.0-model-card-v2, 4.0-edge-policy}.md`.

See:

- `docs/manual.md` — project manual (reconciled in v0.5 against the actual
  v0.3 / v0.4 reality; four eligible cohorts, four voices, 66-hour curation
  budget; Sleepers/Watchers/Recovered & the Well demoted to historical
  sketches).
- `docs/releases/v0.1.0-gate.md` — exact release status and acquisition blockers.
- `docs/releases/v0.2.0-preprocessing-qa.md` — preprocessing QA summary and flagged-recording policy.
- `docs/releases/v0.4.0-final.md` — v0.4 inference + corpus assembly closure.
- `docs/releases/v0.4.0-model-card-v2.md` — v0.4 model card with projection-domain limits.
- `docs/releases/v0.4.0-edge-policy.md` — recorded edge-determinism decision (closes roadmap Open Question #2).
- `docs/releases/v1.0.0-private-preview.md` — private-preview generation,
  validation, access, and human-review handoff.
- `docs/superpowers/specs/` — version roadmap and evidence amendment.
