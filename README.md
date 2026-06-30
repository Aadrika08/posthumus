# Letters to the Thousand

Digital archive of letters to anonymous EEG-dataset participants.

The v0.1 software contract, fake-corpus walking skeleton, rights decisions,
dataset inventory, and channel-compatibility matrix are implemented. The
operator release remains blocked until the account-gated FACED training archive
is downloaded and checksummed. DEAP is now explicitly deferred from the v0.1
release gate while a replacement cross-dataset validation source is reviewed.

```bash
# Committed schema/evidence gate (runs in CI)
uv run python -m pipeline.data.gate_report

# Full operator release gate (requires ignored local datasets)
uv run python -m pipeline.data.gate_report --release

# Resume a public manifest-backed acquisition
uv run python -m pipeline.data.download listeners --jobs 8
```

See:

- `docs/manual.md` — project manual
- `docs/releases/v0.1.0-gate.md` — exact release status and acquisition blockers
- `docs/superpowers/specs/` — version roadmap and evidence amendment
