# Letters to the Thousand

Digital archive of letters to anonymous EEG-dataset participants.

The v0.1 software contract, fake-corpus walking skeleton, rights decisions,
dataset inventory, channel-compatibility matrix, and FACED checksum manifest
are implemented. `v0.1.0` is tagged on the release branch. DEAP is explicitly
deferred while a replacement cross-dataset validation source is reviewed. The
v0.1 technical release gate passes, and the account holder confirmed that the
accepted FACED terms permit local/internal processing for this project.

```bash
# Committed schema/evidence gate (runs in CI)
uv run python -m pipeline.data.gate_report

# Full operator release gate (requires ignored local datasets)
uv run python -m pipeline.data.gate_report --release

# Resume a public manifest-backed acquisition
uv run python -m pipeline.data.download listeners --jobs 8

# Process all Counters recordings and write ignored QA evidence
uv run python -m pipeline.preprocessing.run counters \
  --raw-root pipeline/data/raw \
  --report-root pipeline/qa_reports

# Process all FACED recordings and write ignored QA evidence
uv run python -m pipeline.preprocessing.run faced \
  --raw-root pipeline/data/raw \
  --report-root pipeline/qa_reports

# Process all Imaginers recordings and write ignored QA evidence
uv run python -m pipeline.preprocessing.run imaginers \
  --raw-root pipeline/data/raw \
  --report-root pipeline/qa_reports

# Process all Listeners recordings and write ignored QA evidence
uv run python -m pipeline.preprocessing.run listeners \
  --raw-root pipeline/data/raw \
  --report-root pipeline/qa_reports

# Process all Lonely recordings and write ignored QA evidence
uv run python -m pipeline.preprocessing.run lonely \
  --raw-root pipeline/data/raw \
  --report-root pipeline/qa_reports
```

The preprocessing commands do not persist tensors. They write ignored
`pipeline/qa_reports/<dataset>/dataset-qa.json` reports and must finish with
`<DATASET> QA: PASS`.

See:

- `docs/manual.md` — project manual
- `docs/releases/v0.1.0-gate.md` — exact release status and acquisition blockers
- `docs/releases/v0.2.0-preprocessing-qa.md` — preprocessing QA summary and flagged-recording policy
- `docs/superpowers/specs/` — version roadmap and evidence amendment
