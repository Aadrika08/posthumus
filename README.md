# Letters to the Thousand

Digital archive of letters to anonymous EEG-dataset participants.

The v0.5 release assembles a **265-subject, schema-valid, edged corpus** from
four projection cohorts (Counters, Imaginers, Lonely, Listeners) and renders
it as a force-directed constellation, per-cohort listings, and a public model
card. The earlier v0.1 software contract, fake-corpus walking skeleton, rights
decisions, dataset inventory, channel-compatibility matrix, FACED checksum
manifest, and the v0.3 model baseline are upstream. DEAP is explicitly deferred
while a replacement cross-dataset validation source is reviewed.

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
```

The preprocessing commands do not persist tensors. They write ignored
`pipeline/qa_reports/<dataset>/dataset-qa.json` reports and must finish with
`<DATASET> QA: PASS`.

The v0.4 close-out CLI writes:
- `pipeline/corpus/out/v0.4.0/corpus.json` (265 subjects, ~745 KB)
- `pipeline/corpus/out/v0.4.0/close-report.json` (machine-readable summary)
- `pipeline/corpus/out/v0.4.0/edged-corpus.json` (with `--with-edges`; ~1 MB,
  includes 1 282 cosine edges above 0.85 and per-subject top-3..5 kin lists).

## Web

```bash
cd web
npm ci
npm run build           # prerenders 1 home + 4 cohort pages + 265 letter pages + /the-model
npm run assert-routes   # asserts the prerendered static routes against the corpus
```

The web build consumes `web/public/corpus.json`, which the `prebuild` step
populates from `pipeline/corpus/out/v0.4.0/edged-corpus.json` (or the unedged
`corpus.json`, or the 3-subject fake corpus as a last resort for fresh clones).

The prerendered output:
- `/` — the constellation (265 nodes, 1 282 edges; `react-force-graph-2d`).
- `/{cohort}` — per-cohort listing with citation block (4 routes).
- `/{cohort}/{subject_id}` — single subject page (265 routes).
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
- `docs/superpowers/specs/` — version roadmap and evidence amendment.
