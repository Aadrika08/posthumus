# Letters to the Thousand — Version Roadmap (Design Spec)

**Date:** 2026-06-20
**Version:** v3 (codex-reviewed twice; 5 criticals confirmed addressed; new contradiction + structural majors fixed; threshold-value majors deferred to per-version plans by design)
**Status:** Locked
**Scope:** Whole-project roadmap, v0.1.0 → v1.0.0. Each version is a shippable increment with a hard, measurable acceptance gate.

---

## 2026-06-22 v0.1 evidence amendment

The v0.1 inventory supersedes the roadmap's estimated participant counts and
the assumption that all seven proposed cohorts can enter a shared 14-channel
pipeline:

- **Eligible projection cohorts:** Counters (36), Imaginers (109), Lonely
  (99), and Listeners (21 unique subject IDs across four related snapshots).
- **Sleepers rejected for this model:** Sleep-EDF has 100 participants and 197
  PSG recordings, but only two bipolar EEG derivations (`Fpz-Cz`, `Pz-Oz`).
  These cannot be converted into the locked 14 individual electrodes without
  fabricating spatial information.
- **Watchers source rejected for this model:** the PhysioNet RSVP dataset has
  11 participants but only eight posterior EEG electrodes. Only `O1` and `O2`
  overlap the target, requiring twelve synthetic channels against the binding
  maximum of two.
- **Recovered source rejected as unavailable:** the recorded DOI
  `10.7303/syn25164080` returns 404 and Synapse reports that the entity does not
  exist.
- **FACED remains the mandatory training input for v0.1.** DEAP is deferred
  from the v0.1 release gate because the official host is unavailable during
  the 2026-06-30 audit. A replacement cross-dataset validation source is under
  review before v0.3.

Consequences for later gates:

- The v0.6 pilot changes from Watchers to **Listeners**, the smallest eligible
  cohort.
- The minimum v1 launch corpus is the four v0.1-eligible cohorts above. A
  replacement Watchers dataset may restore that cohort ID only after an
  independent rights, inventory, and compatibility review.
- References below to "Watchers mandatory" or the original seven cohorts are
  historical design assumptions superseded by this amendment.

---

## 0. Context

*Letters to the Thousand* is a digital archive: one-page letters addressed to anonymous participants in open EEG datasets, written from the perspective of an overconfident emotion classifier. Rendered as a force-directed constellation map (each cohort a galaxy, each subject a star, edges = predicted emotional kinship).

The project has four logical subsystems:
1. **EEG pipeline** — preprocessing + feature extraction + emotion classifier (trained on FACED, honestly validated).
2. **Inference** — run the frozen model on projection datasets, produce per-subject prediction records.
3. **Letter engine** — structured-prompt LLM generation + automated fact-check/hedge audit + human curation.
4. **Website** — Next.js constellation visualization + per-subject letter pages + model card.

Full conceptual/ethical detail lives in `docs/manual.md`. This document is **only** the version sequencing + acceptance criteria. It does not restate methodology already in the manual except where needed to define a gate.

### Guiding principles
- **Data-contract-first.** v0.1 defines the *complete* corpus JSON schema (incl. letters, curation state, citations, waveform refs) and proves it end-to-end with a fake 3-subject corpus, so the data contract never blocks later versions.
- **Versioned schema, no silent freeze.** The schema carries a `schema_version` field from v0.1. Changes ship with migrations + fixtures. No hard "freeze" that breaks downstream consumers (codex critical #4).
- **Honesty is a gate, not a feature.** The model card (v0.3) must publish real accuracy + failure modes + domain-shift limits before any letter claims anything.
- **Pilot small.** The full letter chain is debugged on the smallest eligible
  cohort (The Listeners, 21 unique subject IDs) before scaling.
- **Curation is a spanning cost, not a version.** ~155 hrs of editorial work spans v0.6→v0.8.

### Datasets (v0.1 evidence-controlled)
- **Training:** FACED (primary — 123 subj, 32 ch, 9 emotion classes). DEAP was
  originally planned only for a cross-dataset honesty test and is now deferred;
  SEED-V/SEED-VII are the preferred replacement candidates pending access and
  rights review.
- **Eligible projection corpus (265 unique subjects):** Counters (36),
  Imaginers (109), Lonely (99), and Listeners (21).
- **Rejected sources:** Sleepers (100 participants / 197 recordings; two
  bipolar EEG derivations), Watchers (11; posterior-only eight-channel
  montage), and Recovered (unresolvable source identifier).
- **Cleared cohort:** a cohort that passes the v0.1 rights + availability check (§0 rights ledger). Only cleared cohorts enter the pipeline. A cohort that fails is dropped as a volume *before* v0.2 — so every "all datasets / all cohorts" gate wording below means **all cleared cohorts**, never the original 7. Dropping a cohort never makes an earlier gate impossible.
- **Minimum launch corpus:** superseded by the 2026-06-22 amendment: the four
  eligible cohorts are Counters, Imaginers, Lonely, and Listeners.

---

## 1. Architecture (target end state)

```
monorepo/
  pipeline/            # Python: MNE preprocessing, DE features, model, inference, similarity
    config/            # per-dataset adapters (channel maps, sample rates, refs)
    data/              # download scripts + checksums (data itself gitignored)
    corpus/            # generated artifacts: prediction records, constellation JSON, schema + migrations
    model_card/        # published accuracy, confusion matrix, calibration, failure modes
    model_bundle/      # serialized frozen model (see v0.3 bundle contract)
    qa_reports/        # per-dataset preprocessing QA reports
  letters/             # prompt templates, cohort voices, generation + QC scripts, generation manifest
    generated/         # raw LLM output
    curated/           # human-edited, publishable
  web/                 # Next.js static site, reads corpus JSON
    assets/waveforms/  # external waveform snippets (referenced, not embedded)
  docs/                # specs, manual
  .github/             # CI: lockfile install, schema validation, pipeline + web tests
```

Data flows one direction: pipeline → prediction records → constellation corpus JSON → letter engine writes letters back into corpus → web consumes corpus + external waveform assets. **The corpus JSON schema is the central contract** and is versioned (§Corpus contract).

### Corpus contract (defined v0.1, versioned thereafter)
The schema MUST cover, from day one, every field any consumer needs (codex critical #3):
- `schema_version`
- **subject**: dataset, subject_id, cohort, year, institution/city/country, task, duration, n_channels, sampling_rate, + provenance/source-citation per field, + missing-value policy (explicit null + reason)
- **prediction record**: dominant_emotion, 9-class distribution (sums to 1), mean_confidence, highest/lowest-confidence moments (emotion, confidence, recording-relative timestamp), epoch-coverage stats
- **kin edges**: target id, similarity, edge id; determinism policy resolved BEFORE generation (see Open Q #3, now due v0.4)
- **letter**: status (generated/curated/double-read/published/**withdrawn**/**suppressed**), raw ref, curated text, curator, QC result, prompt+model version, takedown reason (when withdrawn/suppressed)
- **citation**: PI, institution, publication, dataset URL, license + redistribution-rights note
- **waveform_ref**: external asset path + checksum (NOT embedded — separate size budget)
- **size budgets**: JSON < 5 MB; waveform assets separate, capped + manifested

---

## 2. Version Roadmap

### v0.1.0 — Foundation + contract
**Goal:** repo + tooling + *complete* data contract proven before real work.
- Monorepo scaffold. Python env (uv/conda) with **lockfile**; Next.js app. **CI green** (lockfile install, lint, schema validation, web build) — runs at every gate hereafter (codex major: tooling).
- Download scripts + checksums for all datasets. **Inventory report** per dataset: actual participant count, available channels, sampling rate, reference, montage.
- **Rights ledger** (codex critical #5): per-dataset documentation that public artistic display + derivative text + waveform-excerpt redistribution are permitted. A cohort without clear rights is flagged, not processed.
- Define **complete, versioned corpus JSON schema** (all fields above) + JSON-schema validator + fixture suite.
- Walking skeleton: fake 3-subject corpus (incl. a letter + waveform ref) → web renders one node + one letter page.

**Gate (all required):** CI green; **all cleared cohorts** (+ FACED) downloaded + checksums verified (a no-go cohort is dropped here, not blocking the gate); inventory report complete; rights ledger complete with go/no-go per cohort; schema validates fixtures; fake corpus renders end-to-end. **Channel-compatibility matrix** produced: per-dataset montage/units/reference/quality, not just name existence — with drop/interpolate/fallback rule per channel, plus a **max-interpolated-channels limit** above which a cohort is ruled scientifically unusable (codex major: harmonization). DEAP is tracked as deferred, not release-required.

### v0.2.0 — Preprocessing pipeline (all adapters)
**Goal:** one unified, tested preprocessing path, with an adapter + QA for every dataset (codex major: v0.2→v0.4 gap).
- Pipeline: 14-channel harmonization, common-average reref, **bandpass 0.5–45 Hz** (revised from 4 Hz — 4 Hz high-pass killed the delta band the DE features require; codex major: filter/delta contradiction), 128 Hz resample, 4 s epochs @ 50% overlap, ICA ocular + amplitude rejection. **Defined fallback** when ICA can't isolate ocular components or supporting channels absent.
- Config-driven adapters for **all cleared** training + projection datasets. The
  cross-dataset validation adapter will target the approved DEAP replacement
  once access and rights review are complete.
- **Per-dataset QA report** (`qa_reports/`): channel mapping, bad channels, retained/rejected epochs, ICA outcome, recording coverage, adapter failures.

**Gate:** every cleared dataset (FACED, approved cross-dataset replacement source, all cleared projection cohorts) passes through identical pipeline. Output tensor spec fixed + asserted: shape `[epochs, 14, 512]`, channel order, µV units, common-avg ref, 128 Hz, filter tolerance, max rejection rate. QA report reviewed + signed per dataset. Unit tests per stage.

### v0.3.0 — Model + honest validation (HARD GATE)
**Goal:** real classifier with published, honest limits + a loadable frozen bundle.
- DE features (5 bands × 14 channels). **All learned transforms (scaler, calibration, model) fitted inside each LOSO fold** — no leakage. Predefined hyperparameter-selection protocol + fixed seeds. SVM-vs-MLP decided here against a predefined baseline target.
- LOSO CV on FACED. Report: per-emotion accuracy, confusion matrix, **calibration curve (with the specific probability-calibration method for the chosen classifier)**, reproducible-run tolerance.
- **FACED→replacement cross-dataset test** with an explicit, justified ontology
  mapping (codex critical #1): documented mapping, excluded classes, metric,
  threshold. If no defensible mapping exists, cross-dataset claim is reframed
  as a qualitative domain-shift demonstration, not an accuracy number.
- **Model bundle** (codex major: handoff) serialized to `model_bundle/`: feature order, channel order, scaler, class map, calibration, config, artifact hash. Load-tested.
- **Model card v1** published.

**Gate:** model card published with real numbers + stated calibration method; reproducible run within tolerance; no-leakage evaluation; loadable hashed model bundle. Ontology mapping documented OR cross-dataset claim reframed. No downstream version proceeds without this.

### v0.4.0 — Inference + prediction records (cohort-gated)
**Goal:** per-subject prediction artifacts, delivered cohort by cohort (codex major: atomic-7 risk).
- Run frozen v0.3 bundle on each projection subject, reusing v0.2 preprocessing + QA.
- Per-subject record: dominant emotion, 9-class distribution, mean confidence, hi/lo-confidence moments with recording-relative timestamps, epoch coverage.
- **Domain-shift diagnostics per cohort** (codex critical #2): confidence-distribution report, feature/embedding drift vs FACED, OOD indicators. Projection confidence is reported as *post-domain-shift*, explicitly NOT comparable to held-out validation confidence.
- **Metadata extraction** (codex major: missing step): year, location, task, duration, channels, sampling rate per subject — normalized, provenance-tagged, missing-value policy applied — written into corpus per schema. Required before v0.6.
- **Edge-determinism decision made here** (moved earlier; blocks v0.5).

**Gate:** resumable, cohort-level batches. Per cohort: 100% subjects have a schema-valid, **semantically-valid** record (finite confidences, distribution sums to 1, valid class order, timestamps within bounds, coverage reported); domain-shift report attached; metadata complete. One problematic dataset blocks only its own cohort. **Model card v2** published, incorporating per-cohort domain-shift findings — required before `/the-model` ships in v0.7.

### v0.5.0 — Constellation data
**Goal:** the assembled corpus artifact the site consumes.
- Cosine similarity across all subjects' 9-dim distributions. Edges per the v0.4 determinism decision; threshold `>0.85`. Per-subject kin list (top 3–5), deterministic tie handling, no self-edges.
- Waveform snippet assets extracted, normalized, serialized to `assets/waveforms/` with checksums + manifest (codex major: waveform contract).
- Assemble corpus JSON < 5 MB.

**Gate:** corpus JSON containing all surviving subjects + edges; schema-validated + semantically-validated (valid kin counts, no self-edges, size budget enforced, waveform manifest resolves); loads in web skeleton.

### v0.6.0 — Letter engine (pilot)
**Goal:** prove the letter chain on the smallest eligible cohort.
- Prompt template + 7 cohort voice guides. Prompt enumerates **exactly which corpus fields are permitted facts** (codex major: examples contradict contract — manual sample letters used "shame"/non-existent class + task-accuracy + "Tuesday" not in schema; reconcile examples to the 9-class ontology + permitted-field list).
- LLM integration with **generation manifest**: prompt version, model version, seed/params, raw↔curated linkage, retry/idempotency, rate-limit + cost budget (codex major: LLM ops).
- Automated QC: banned-term/fact-check scan (no invented names/places/biography beyond permitted fields), hedge audit (every emotional claim hedged).
- Generate **The Listeners (21 unique subject IDs)** only. Curate, iterate
  prompt, **lock editorial standard**.

**Gate:** editorial standard written down (checklist + prohibited-claim taxonomy + reviewer fields). 21 curated letters each with a recorded human sign-off, **written back into the corpus JSON** (letter text + status + QC + provenance fields populated and re-validated against schema). QC scripts catch banned terms + unhedged claims on a labeled test set. Generation manifest reproduces any letter.

### v0.7.0 — Website (Listeners volume, private preview)
**Goal:** one cohort fully navigable in the real UI, with safeguards present (codex major: safeguards-too-late). Marked **private preview**, not public.
- react-force-graph constellation. Single-subject letter pages (serif body, mono metadata). EEG waveform (from manifest) + distribution bar chart.
- **`/the-model` model-card page + citations present for the shown cohort** (manual calls `/the-model` critical — cannot show letters without it).
- Reads real corpus JSON (Listeners subset).
- **Accessibility + perf baselines established now** (keyboard nav, reduced-motion, contrast, node/edge perf budget) so the force graph isn't re-architected at v1.0.

**Gate:** Listeners browsable (constellation → node → letter) on a non-public preview URL; `/the-model` + citations live; a11y + perf baselines documented + met.

### v0.8.0 — Letters at scale (cohort releases)
**Goal:** all letters generated + curated, released per cohort.
- Generate remaining letters cohort by cohort. Curation pipeline + per-letter status tracking. Tone-consistency pass.
- Sensitive cohorts (Lonely, Recovered & Well) double-read with recorded evidence.

**Gate:** per cohort: 100% subjects have a curated, QC-passing letter with sign-off in `letters/curated/` **and written back into the corpus JSON (status/text/QC/provenance populated, schema-revalidated)**; sensitive cohorts have double-read evidence.

### v0.9.0 — Full site + beta
**Goal:** complete feature set, real readers.
- Filters: cohort, dominant emotion (recolor), confidence ("ones the model couldn't read"), random.
- `/about` (method/ethics/limits/acknowledgements), all per-cohort citation pages.
- Kin sidebar, client-side search (FlexSearch/Fuse).
- **Opt-out pathway operationalized** (codex major): named owner, takedown workflow, response-time target, static-rebuild procedure.
- Beta with 5–10 readers; collect + triage feedback.

**Gate:** all manual §VI routes live; opt-out workflow tested end-to-end (request → takedown → rebuild); beta exit criteria met (defined issue-severity bar resolved).

### v1.0.0 — Launch
**Goal:** public release.
- All four v0.1-eligible cohorts live. Accessibility audit (keyboard, contrast, reduced-motion) against target. Perf pass on full graph against budget. Final tone/polish.
- Public deploy (Vercel/Netlify static).

**Gate:** auditable ethics checklist (manual §VII) all satisfied; a11y target met on stated browser/device matrix; perf budget met on full corpus; no broken routes; rights ledger clears every published cohort.

---

## 3. Cross-cutting / spanning concerns
- **Curation labor** (~155 hrs) spans v0.6→v0.8; parallel workstream, cohort-released.
- **Ethics commitments** woven through v0.1 (rights ledger), v0.3 (model card + domain-shift), v0.6 (QC + permitted-fields), v0.8 (sensitive double-read), v0.9 (citations/opt-out), v1.0 (final audit).
- **Schema versioning** from v0.1; every change bumps `schema_version` and ships a migration + updated fixtures. **Universal schema gate:** any version that changes the schema MUST, at its gate, run all migrations successfully end-to-end and re-validate every existing consumer (pipeline outputs, letter engine, web) against the new version. CI enforces this on every PR, not just v0.1.
- **CI** from v0.1; gates re-run it.

## 4. Open questions
1. **LLM provider for letters** — Claude (named for transparency?) vs anonymous. **Decide by v0.6** (affects provenance).
2. **Edge determinism vs stochastic** — **moved to v0.4** (blocks v0.5 data; manual Open Q #3).
3. **Hand-crafted DE vs learned EEGNet** — committed to DE (interpretable confusion matrix). EEGNet post-v1.0 only.
4. **Living-archive vs fixed-corpus** — affects whether v1.0 is terminal + schema growth policy. **Decide by v0.9.**

## 5. Risks (codex-reviewed)
- **Channel/format heterogeneity** — mitigated by v0.1 compatibility matrix + v0.2 all-adapter gate.
- **Cross-dataset/projection-domain validity** (critical) — FACED→the approved replacement source is still only emotion-elicitation; real deployment is sleep/arithmetic/rest. Honesty requires per-cohort domain-shift diagnostics (v0.4), not a single accuracy number.
- **Confidence validity under domain shift** — projection confidence reported as post-shift, never as held-out-equivalent.
- **Schema evolution** — versioned + migrated, never silently frozen.
- **Curation bottleneck** — piloted at v0.6, cohort-released v0.8.
- **Dataset rights/availability** — rights ledger and scientific compatibility
  matrix at v0.1; the launch corpus is the four eligible cohorts.
- **Filter/delta contradiction** — fixed: high-pass lowered to 0.5 Hz.

## 6. Deferred specifics (resolved in per-version implementation plans)
Two kinds of deliberate deferral:

**a) Threshold values.** Several gates name a threshold without a number: v0.2 filter tolerance + max rejection rate, v0.1 max-interpolated-channels limit, v0.4 domain-shift metrics + disposition rule (action when a cohort shows extreme shift), v0.3 qualitative-fallback acceptance criterion, v0.5 waveform snippet duration/channel/normalization/selection rule, v0.7 perf budget, v1.0 a11y target + browser/device matrix. Values depend on what v0.1 inventory + v0.2 QA reveal. Each is a **required deliverable of its version's implementation plan**, chosen against real data and recorded in the gate checklist or model card. The *requirement* to set them is gated above; the *number* waits for data.

**b) Over-scoping splits.** Codex flagged v0.1/v0.3/v0.6 as doing a lot. Acknowledged — resolved when each version's plan is written, not pre-split here, to avoid over-fitting the roadmap before real constraints land.

## 7. Rights + availability check (referenced by §0)
Per-dataset, before any processing: (a) **availability** — downloadable + checksummed; (b) **rights** — license permits public artistic display, derivative text, and redistribution of waveform excerpts. Both pass → cohort **cleared**. Either fails → cohort dropped as a volume at v0.1, recorded in the rights ledger.
