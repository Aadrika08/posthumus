# Decisions

What was rejected, and why. Kept because the reasons are the expensive part —
without them, the next person re-runs the same audits and reaches the same
conclusions two weeks later.

---

## Datasets

Nine sources were registered in `pipeline/data/datasets.toml`. Four are in the
shipped corpus. The other five are recorded here rather than deleted, so the
registry keeps its own history.

### In the corpus

| Cohort | Source | Subjects | Task |
|---|---|---:|---|
| Counters | PhysioNet `eegmat` | 36 | mental arithmetic |
| Imaginers | PhysioNet `eegmmidb` | 109 | imagined limb movement |
| Listeners | OpenNeuro BCMI-MIdAS | 21 | affective music |
| Lonely | OpenNeuro `ds007827` | 99 | auditory oddball |

### Rejected after acquisition

Both were downloaded and checksum-verified before being rejected. The rejection
is scientific, not administrative.

**Sleepers** — Sleep-EDF Expanded, 100 participants. Rejected: the recordings
provide **two bipolar derivations only**. The 14-channel target montage cannot
be constructed from them, and the binding limit of two interpolated channels
cannot rescue it.

**Watchers** — RSVP task, 11 participants. Rejected: **twelve of the fourteen
target channels are absent**.

Neither was rejected for rights reasons. Both cleared rights. They simply cannot
be harmonised into the montage every other cohort shares, and faking that
harmonisation would have been the dishonest option.

### Unretrievable

**Recovered** — the Cuban-COVID reference from the original roadmap. The
registered DOI returns 404 and Synapse reports that `syn25164080` does not
exist. Kept in the registry as a tombstone so nobody spends an afternoon
rediscovering that it is gone.

---

## Training data and the missing second dataset

The model has **never been validated against a dataset other than FACED**. This
is the single largest limitation in the project, and it is the result of access,
not of choice.

### DEAP — deferred, 2026-06-30

The original cross-dataset validation target. Deferred as a release blocker
because:

- The official QMUL host was unavailable during the audit.
- Access requires a signed EULA and emailed credentials; the archived access
  workflow confirms the preprocessed archive cannot be obtained without them.
- Retaining it as a blocker would have prevented a defensible FACED-first
  release without adding scientific value to the software contract.
- Ontology fit is weak regardless: it needs a nine-class emotion space mapped
  onto valence/arousal.

Still registered as a deferred fallback if official access is restored.

### SEED-VII / SEED-V — preferred replacement, blocked on application

The preferred replacement track, and a **better fit than DEAP ever was**: raw
high-density EEG with categorical emotion labels. SEED-VII has the closest
class-space coverage to FACED of anything evaluated.

- SEED-VII: 20 subjects, seven emotion categories, raw `.cnt`, DE features,
  trigger files, 62-channel montage.
- SEED-V: 16 subjects, five emotion categories, raw `.cnt`, DE features.
- Access is request-gated: complete the licence agreement, upload it through the
  official apply page, receive a download link after review.
- The licence limits use to academic research and forbids redistribution of the
  dataset or portions of it, except small portions clarifying academic
  publications.

**Open caveat.** The published licence text names SEED, SEED-IV, SEED-VIG,
SEED-V, SEED-GER and SEED-FRA — but **does not name SEED-VII**. The site routes
SEED-VII through the same apply/download flow, so it remains the preferred
technical candidate, but its applicable terms must be confirmed before any
rights decision goes to `go`.

This is blocked on an application, not on technique.

### DREAMER and AMIGOS — rejected

Not recommended as primary replacements.

Both are Emotiv-class 14-channel datasets, which sounds like an exact match for
the target montage and is not. **Fourteen channels is not the same as *our*
fourteen channels**: C3/C4, P3/P4 and Fp1/Fp2 are not cleanly covered by that
montage.

Secondary problems during the audit: DREAMER's official Figshare page returned a
web challenge, so current metadata could not be verified; AMIGOS is hosted under
the same QMUL family as DEAP and failed TLS verification.

### If access is granted

Adding a second dataset changes the project's central claim. Every disclosure
string that currently says the model is validated only on FACED, and every
description of the projection cohorts as artistic rather than measured, must be
revisited at the same time. Register the new source with
`release_required = false` until rights, inventory, channel compatibility and
manifest evidence are all complete.

---

## Model architecture

Decided at the v0.3 design stage. Full detail in [`model-card.md`](model-card.md).

**Chosen: a FACED-only linear baseline first.** Balanced multinomial logistic
regression over 70 DE features. It uses the already-verified archive and the
existing preprocessing path, reaches a real model card quickly, and labels the
missing cross-dataset result as deferred rather than pretending it exists.

**Rejected: EEGNet or another neural model.** It may have improved eventual
accuracy, but it introduces leakage, calibration and reproducibility risk before
the baseline contract was proven. Higher accuracy was never the objective — a
legible, auditable model was.

**Rejected: waiting for SEED/DEAP access before modelling at all.** It would
have produced a stronger cross-dataset story, but it blocks all model work on
external access that is not under repository control.

### A correction

Earlier documentation stated that SVM and shallow MLP were "considered and
explicitly discarded", citing the v0.3 design spec. **That spec contains no such
comparison.** An SVM-versus-MLP evaluation appears in the v0.1 roadmap as a
*planned* decision point; it was never run, and the v0.3 design superseded it by
choosing the linear baseline and deferring neural models entirely.

The claim has been removed rather than repeated. The rejected alternatives were
the two above.

---

## Engineering decisions worth keeping

**Two gates, not one.** A committed-evidence gate runs in CI with no datasets
present; a separate operator gate requires the local, un-redistributable data.
This is why CI can verify the contract without ever holding the corpus.

**Subject identity is not recording identity.** `Subject00_1` and `Subject00_2`
are one person; `S001R01..S001R14` are one person. Folding these correctly is
what makes the count 265 rather than 2,036.

**Global `corpus_id`.** Raw subject IDs collide across datasets, so every graph
identity, edge endpoint and URL uses `<cohort>/<subject_id>`. This was a
retrofit, and it is the kind of thing that is much cheaper to decide once.

**Generated artifacts do not live in `docs/`.** They live in
[`pipeline/artifacts/`](../pipeline/artifacts/) with a README saying so. A
directory called `docs` that a pipeline run can overwrite is a trap.
