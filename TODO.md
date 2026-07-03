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

1. Review the v0.3 FACED-only baseline numbers and decide whether to tag the
   branch as the honest v0.3 baseline or add another baseline model before
   tagging.
2. When GitHub is ready:
   - add `origin`;
   - refresh `gh auth`;
   - push `master`, `release/v0.1.0-closure`,
     `feature/v0.2-counters-preprocessing`,
     `feature/v0.3-faced-model`, and tag `v0.1.0`.

## v0.3 model work

1. Create a v0.3 model branch after master integration. Done.
2. Define FACED label extraction from official FACED materials. Done:
   - FACED event-label audit utility implemented.
   - Labels are derived per subject from `Data.zip` event annotations:
     each video uses the last 30 seconds before the subject-specific `102`
     event marker.
   - Video IDs are mapped through the official `Code.zip` `video2label()`
     source.
   - Real audit passed for 123 subjects and 3,444 video intervals.
3. Feature extraction is implemented and tested:
   - 14 target channels;
   - 4-second retained epochs;
   - differential entropy features;
   - fixed feature order.
4. Leakage-safe evaluation is implemented and tested:
   - subject-level grouping;
   - LOSO cross-validation;
   - scaler/model/calibration fit inside each fold only.
5. FACED-only baseline training is implemented and run:
   - balanced logistic baseline;
   - fixed C=1.0 for repeatable runtime;
   - fixed seeds/config;
   - confusion matrix, per-class report, ECE, and sub091 sensitivity fields.
   - Real FACED LOSO result: 0.1983 overall accuracy, 0.1959 balanced
     accuracy, 0.1884 macro F1, and 0.0132 mean one-vs-rest ECE.
6. Model-card writer is implemented and the v0.3 model card is generated:
   - FACED-only validation;
   - no independent cross-dataset validation until SEED/alternative clears;
   - known domain-shift limits for projection cohorts.
7. Bundle helpers are implemented and the v0.3 manifest is generated:
   - local binary bundle path remains ignored under `pipeline/model_bundle/`;
   - committed manifest records a relative bundle path, SHA-256, dependency
     versions, class order, feature count, and selected metrics.

## Open blockers

- GitHub remote is not configured.
- `gh auth` token is invalid.
- SEED/DEAP replacement access and rights are not cleared.
- The raw FACED archive is currently symlinked from
  `/home/utkarsh/Downloads/Data.zip`; do not delete it unless the project raw
  cache gets a real copy.
- The FACED code archive is currently symlinked from
  `/home/utkarsh/Downloads/Code.zip`; do not delete it unless the project raw
  cache gets a real copy.
