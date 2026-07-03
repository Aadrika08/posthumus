# Project TODO

Last updated: 2026-07-03

## Current local release state

- `v0.1.0` is tagged locally on `release/v0.1.0-closure`.
- v0.1 strict release gate passed with FACED present and DEAP deferred.
- `master` now includes the v0.1 release closure and v0.2 preprocessing work.
- v0.2 preprocessing adapters/QA are complete for:
  - Counters
  - Imaginers
  - Listeners
  - Lonely
  - FACED
- Integrated `master` validation passed:
  - `uv run ruff check .`
  - `uv run pytest -v`
  - `uv run python -m pipeline.data.gate_report --release`
- DEAP is deferred. SEED-VII/SEED-V remain the preferred replacement candidates
  for later cross-dataset validation, pending access and rights review.
- GitHub push is blocked until a remote is configured and `gh auth` is repaired.

## Completed integration steps

1. Merged local release/v0.1 work into `master`.
2. Merged local v0.2 preprocessing work into `master`.
3. Re-ran validation on integrated `master`.
4. Created `feature/v0.3-faced-model` from validated `master`.

## Immediate next steps

1. Approve the v0.3 model design before implementation.
2. When GitHub is ready:
   - add `origin`;
   - refresh `gh auth`;
   - push `master`, `release/v0.1.0-closure`,
     `feature/v0.2-counters-preprocessing`,
     `feature/v0.3-faced-model`, and tag `v0.1.0`.

## v0.3 model work

1. Create a v0.3 model branch after master integration. Done.
2. Define FACED label extraction from `Data.zip`. In progress:
   - FACED stimulus-table audit utility implemented.
   - Training is blocked until a verified non-sensitive
     `pipeline/data/raw/faced/stimuli.csv` is extracted from official FACED
     `Code.zip` or documentation.
3. Implement feature extraction:
   - 14 target channels;
   - 4-second retained epochs;
   - differential entropy features;
   - fixed feature order.
4. Implement leakage-safe evaluation:
   - subject-level grouping;
   - LOSO cross-validation;
   - scaler/model/calibration fit inside each fold only.
5. Train first baseline:
   - simple SVM or logistic baseline first;
   - fixed seeds/config;
   - confusion matrix and per-class metrics.
6. Draft model card v1:
   - FACED-only validation;
   - no independent cross-dataset validation until SEED/alternative clears;
   - known domain-shift limits for projection cohorts.
7. Freeze a model bundle only after the model-card numbers are reproducible.

## Open blockers

- GitHub remote is not configured.
- `gh auth` token is invalid.
- SEED/DEAP replacement access and rights are not cleared.
- FACED stimulus timing/label table has not yet been verified from official
  FACED materials; do not train the v0.3 classifier until the audit passes.
- The raw FACED archive is currently symlinked from
  `/home/utkarsh/Downloads/Data.zip`; do not delete it unless the project raw
  cache gets a real copy.
