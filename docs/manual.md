# Letters to the Thousand

*A project manual.*

A digital archive of one-page letters addressed to every anonymous participant in a curated set of open EEG datasets, written from the perspective of a 21st-century emotion classifier that cannot know them, addressed to subject IDs that cannot answer. Rendered as a constellation map: each cohort a galaxy, each star a stranger, drawn together by what an algorithm believes they shared.

---

## Current private-preview status — 2026-07-26

The implementation target is a restricted review preview, not a public
release. It contains all 265 generated drafts and preserves automated findings
for the team instead of hiding exceptions: 243 currently have no automated
findings, while 22 need human attention (eight individual shape/fact
exceptions and fourteen exact-span originality flags). Every page labels the
text generated, unreviewed, not participant testimony, and not
publication-ready; flagged pages add a specific editorial-repair warning.
Minimax M3 runs through OpenCode with reasoning disabled for this constrained
task. Humans retain publication authority. All 265 final hashes need a primary
read, and all 99 Lonely hashes need a distinct second reader before public
release.

The corpus contract is schema v1.1. Subject display IDs overlap across datasets,
so graph identity and edges use the globally unique
`<cohort>/<subject_id>` form. Recording durations now come from EDF/BDF headers
and aggregated confidence moments retain their recording IDs. EEG waveform
material is omitted because publication clearance is not confirmed. Takedown
and correction requests go to `hello@aadrikas.space`.

## I. The Statement

For half a century, neuroscientists have asked strangers to sit in rooms and have their scalps measured. Those strangers did math, watched movie clips, slept through whole nights, imagined moving limbs that didn't move, listened to music they hadn't chosen. Their recordings were deposited into public archives under subject IDs and dataset codes. They became open science.

We now have machine-learning models that claim to read emotion from those signals. The models are wrong, often. They are also unfailingly confident. Trained on a few dozen students watching short films, they will tell you that a stranger sleeping in the Netherlands in 1989 felt grief at 03:47. They will say it without hedging.

*Letters to the Thousand* takes that algorithmic overconfidence and treats it as a séance. We run modern emotion classifiers across every available participant in a chosen archive of open EEG datasets, and for each subject we generate a one-page letter that uses only what we actually know — the dataset, the year, the task they were given, the duration of their recording, the predicted emotion the model assigned, and the confidence with which it lied. The letters do not invent biography. They do not give the strangers names. They address them by the only identifier history left behind: *Subject 037. Participant 023. S-014.*

What emerges is not science. It is an inverted memorial — a way of dignifying anonymous human data by pointing at exactly what was done to it, including by us. The project is honest precisely because it admits its own ghosts.

---

## II. Conceptual Lineage

This work sits at the intersection of four traditions worth naming explicitly:

The literary-archival: Edgar Lee Masters's *Spoon River Anthology* gave a one-page voice to each gravestone in a fictional cemetery. W.G. Sebald built whole novels around anonymous archival photographs. Christian Boltanski piled thousands of strangers' photographs into installations that became elegies through accumulation. *Letters to the Thousand* is their grandchild in code.

The brain-art lineage: Refik Anadol turned EEG into data sculptures (*Melting Memories*). Lisa Park used brainwave sensors to vibrate water in *Eunoia*, organizing her work around Spinoza's 48 categories of emotion. Luciana Haill has spent two decades making EEG into surrealist material. *Letters to the Thousand* differs by working entirely from data the artist did not collect — the subjects are not present, never were, never will be.

The ethics-of-data tradition: artists like Mimi Onuoha (*The Library of Missing Datasets*) and Stephanie Dinkins have made the politics of data visible. This project asks: what does it mean to inherit a stranger's brainwaves from an open repository? What do we owe them?

The honest-fiction tradition: every entry in the corpus is openly speculative. The letters tell the reader, on the page, that the prediction is a guess. The séance announces itself. There is no claim of accuracy because accuracy is not the medium. Projection is.

---

## III. The Corpus

The project draws on two categories of dataset: **training data** (labeled emotional EEG used to build the classifier) and **projection data** (anonymous EEG that the trained classifier reads emotion into, despite those recordings not being designed for emotion analysis).

### Training datasets (model is trained on these)

| Dataset | Participants | Channels | Emotion labels |
|---|---|---|---|
| FACED | 123 | 32 | 9 categories (amusement, inspiration, joy, tenderness, anger, fear, disgust, sadness, neutral) |
| DEAP | 32 | 32 | Valence / arousal / dominance (continuous) |
| SEED | 15 | 62 | Positive / neutral / negative |
| EmoEEG-MC (OpenNeuro ds005540) | 60 | 64 | Multi-context (video + imagery) |

**Primary recommendation:** FACED. Nine emotion categories beats binary valence/arousal for poetic vocabulary, and the larger subject pool (123) gives more cross-subject generalization headroom.

### Projection datasets (the strangers we write to)

Each becomes one **volume** in the final work.

| Cohort | Source | Participants | v0.1 disposition |
|---|---|---:|---|
| **The Counters** | PhysioNet EEG During Mental Arithmetic | 36 | Eligible |
| **The Imaginers** | PhysioNet EEG Motor Movement/Imagery | 109 | Eligible |
| **The Lonely** | OpenNeuro ds007827 | 99 | Eligible; seven records carry recommended exclusion flags |
| **The Listeners** | OpenNeuro ds002722–ds002725 | 21 unique IDs | Eligible |

**Current eligible corpus: 265 strangers across 4 cohorts.** The title remains
aspirational; additional volumes require the same rights, availability, and
channel-compatibility gate. The original seven-cohort, ~620-subject estimate is
superseded by the v0.1 inventory and is documented in the v0.4 closure report at
`docs/version-history.md`.

**Historical sketches (excluded from the corpus).** Three cohorts that appeared
in earlier drafts of this manual are not part of the project:

- **The Sleepers** (Sleep-EDF expanded). Rejected for this model: only two
  bipolar EEG derivations, which the locked 14-channel target cannot reconstruct.
- **The Watchers** (RSVP). Rejected for this model: only O1 and O2 overlap the
  target channels, which would require twelve interpolations and exceed the
  two-channel scientific ceiling.
- **The Recovered & the Well** (Cuban-COVID reference). Rejected: the registered
  DOI returns 404 and Synapse reports the source does not exist.

Their voice descriptions in §V below are kept as historical sketches only — do
not generate letters for them.

---

## IV. Scientific Methodology

The project is poetic in intent but rigorous in execution. Sloppiness undermines the séance — if we don't *actually* run a real classifier with a real, reported accuracy, the work collapses into mysticism. The model must be real, its limits honest.

### Pipeline overview

```
Training data (FACED)
        │
        ▼
   Preprocessing → Feature extraction → Model training → Honest validation
        │                                                       │
        │                                                       ▼
        │                                              Reported accuracy
        ▼                                              + confusion matrix
Projection data (Counters, Imaginers,                              │
                Lonely, Listeners)                                │
        │                                                       │
        ▼                                                       │
   Same preprocessing → Same features → Inference ─────────────┘
                                               │
                                               ▼
                        Per-subject prediction aggregation
                                               │
                                               ▼
                        Structured prompt → LLM → Letter
```

### Preprocessing

EEG datasets are notoriously inconsistent — different channel counts, sampling rates, references, filtering. A unified pipeline is required:

1. **Channel harmonization.** Reduce all datasets to a common channel subset (typically 14 channels available across most datasets: Fp1, Fp2, F3, F4, F7, F8, C3, C4, T7, T8, P3, P4, O1, O2). This is the locked v0.1 contract; cohorts that cannot reach these channels without more than two interpolations are scientifically rejected (Sleepers, Watchers).
2. **Re-reference** to common average.
3. **Bandpass filter** 0.5–45 Hz (preserves the delta band used by the DE features while dropping slow drift and line noise).
4. **Resample** to a common rate, 128 Hz.
5. **Epoch** into fixed-length windows (4 seconds with 50% overlap is standard for emotion work).
6. **Artifact rejection.** Independent Component Analysis (ICA) for ocular artifacts is the *ideal* pipeline, but the validated v0.2 path treats it as optional: it is run when validated EOG references exist (Lonely defers it explicitly because the dataset does not carry per-subject EOG labels in the committed sidecars). The *common* rejection mechanism is amplitude: any epoch whose peak-to-peak excursion exceeds 1000 µV is dropped.

### Feature extraction

The locked v0.3 feature set is differential entropy (DE), one feature per (channel × band) pair:

- **Channels:** 14 (the locked target set above).
- **Bands:** delta 1–4 Hz, theta 4–8 Hz, alpha 8–14 Hz, beta 14–31 Hz, gamma 31–45 Hz.
- **Total:** 70 features per epoch.
- **Definition:** `0.5 * log(2πe * var(filtered_epoch))` after bandpass filtering with a 4th-order Butterworth zero-phase filter (see `pipeline/model/features.py`).

DE is the standard for EEG emotion recognition and the most interpretable: each coefficient is tied to a physical channel and band, which keeps the model's wrongness auditable.

### Model & honest validation

The locked v0.3 classifier is a balanced logistic regression with fixed C=1.0 and a StandardScaler pipeline, evaluated by leave-one-subject-out across the 123 FACED subjects. Neural models — EEGNet and similar — were considered and deferred, on the grounds that they add leakage, calibration and reproducibility risk before the baseline contract is proven; higher accuracy was never the objective. Waiting for SEED/DEAP access before modelling at all was also rejected, as it blocks every model decision on access outside repo control. See `docs/decisions.md`.

Reported metrics from the committed v0.3 model card (`docs/model-card.md`, 44 664 labeled epochs, 123 LOSO folds):

- **Overall accuracy:** 0.1983
- **Balanced accuracy:** 0.1959
- **Macro F1:** 0.1884
- **Expected calibration error:** 0.0132 (mean one-vs-rest)
- **Sensitivity overall accuracy without sub091:** 0.1983
- **Sensitivity balanced accuracy without sub091:** 0.1958

These numbers are at or barely above the 9-class chance baseline of 0.111. The model is an honest, reproducible baseline, **not** an accuracy claim. The art object depends on the wrongness being visible. The model's release card (`docs/model-card.md`) names the projection-domain limits, the alphabetical-to-locked class-order reconciliation, and the cohort-level confidence profile (most subjects sit below the 0.35 mean-confidence threshold on out-of-training cohorts).

Cross-dataset validation is not yet established. DEAP was deferred on 2026-06-30 (`docs/decisions.md`) and SEED-V/SEED-VII remain the preferred replacement candidates pending rights and access review. Until a replacement cross-dataset source is approved, the work relies on FACED-only validation plus projection-domain diagnostics.

Confusion-matrix rows, per-class precision/recall/F1, and the labelled confusion matrix itself appear in `docs/model-card.md`. The matrix is intentionally honest — diagonal dominance is weak and confusion is broadly distributed across classes.

### Inference on projection datasets

For each projection subject:

1. Apply identical preprocessing pipeline.
2. Run the trained model on every 4-second window.
3. Aggregate per-subject:
   - Dominant predicted emotion across all windows
   - Distribution of predictions (e.g., 40% neutral, 22% sadness, 18% tenderness, …)
   - Mean confidence
   - Highest-confidence moment (which window? what was happening in the task at that moment?)
   - Lowest-confidence moment (the model's silences)

This per-subject summary is the **prediction record** that gets passed to the letter generator.

### Cross-subject emotional kinship (for the visualization)

For every pair of subjects across the corpus, compute the cosine similarity of their prediction distributions (the 9-dimensional vector of how often each emotion was assigned). Pairs with similarity ≥ 0.85 are eligible for the constellation graph. Each subject nominates at most its five strongest candidates; the stored graph is the undirected union of those nominations, and the displayed kin list is capped at five. Subjects with fewer than three threshold-clearing candidates keep an honest smaller list. The deterministic tie-handling, cross-cohort tie-break, global `corpus_id`, and `edge_id` policy are recorded in `docs/edge-policy.md` and implemented in `pipeline/corpus/edges.py`. The resulting constellation is what creates the inter-cohort web — e.g. an Imager from 2009 linked to a Listener from 2022 because the model believes they felt similarly.

---

## V. The Letter Generation Engine

Each letter is generated by passing a privacy-minimised subject packet to
OpenCode `1.18.5` using `minimax/MiniMax-M3`, agent `general`, variant `none`.
The packet contains only allowlisted corpus facts and deterministic variation
directions—no raw paths, waveform data, participant scores, or private review
metadata.

The executable contracts live at `letters/editorial-standard.md`,
`letters/prompts/v1.md`, and `letters/voices/*.md`. Drafts are 150–220 words,
end with the exact subject ID, use at most four numeric claims, and return a
machine-readable object with used fact IDs. The input packet is authoritative;
other repository prose is not participant evidence.

### Cohort voices

Each of the four projection cohorts has a distinct register:

- **The Counters:** clinical-sympathetic, occasionally funny. Acknowledges the absurdity of being scored for grief while doing arithmetic.
- **The Imaginers:** wistful, reverent. Movement-as-metaphor.
- **The Lonely:** slow, careful, unsentimental. The cohort name is never treated
  as a diagnosis or participant fact; no loneliness score enters generation.
- **The Listeners:** attentive and lightly rhythmic. No song, artist, lyric,
  preference, memory, or reaction is invented.

### Cohort voices that are no longer in scope

The historical voice sketches in earlier drafts of this manual included three additional registers. They are kept here only so reviewers can see what was abandoned; **do not generate letters for these cohorts**:

- **The Sleepers** (historical sketch, excluded). Sleep-EDF was rejected at v0.1 for the locked 14-channel target (see §III). The voice description (nocturnal, tender, weather-aware, present-tense leaning) is preserved as a placeholder in case a future sleep dataset passes the channel-compatibility gate.
- **The Watchers** (historical sketch, excluded). RSVP was rejected at v0.1 for the same reason.
- **The Recovered & the Well** (historical sketch, excluded). The Cuban-COVID reference is unresolvable: the registered DOI returns 404 and Synapse reports the ID does not exist (`docs/decisions.md`).

### Quality control

Letters are not published unedited. After generation:

1. **Fact-checking pass:** automated check that no banned terms appear (invented names, places, biographical claims beyond metadata).
2. **Human curation:** the artist reads every letter. Edits are made for voice, restraint, and dignity. Anything that drifts into sentimentality or false intimacy is rewritten.
3. **Hedge audit:** every assertion about feeling must be hedged (model believes, it is possible that, perhaps).

Expected curation effort: ~15 minutes per letter. For the current 265-letter
corpus, that is **~66 hours** (265 × 0.25 h). This figure is consistent across
§V and §VIII; the earlier 155-hour estimate was inherited from a 620-subject
legacy planning number and is superseded.

The executable QC and editorial-standard checklist now live under `letters/`.
Automated checks cover shape, unsupported numeric claims, biography/diagnosis
patterns, emotional vocabulary, hedging, exact 12-word reuse, and five-gram
similarity. They are conservative detectors, not a replacement for the
post-generation human review.

---

## VI. The Website / Constellation Architecture

The interface is the work as much as the letters are. The model: a force-directed graph constellation, modeled in spirit after the LinkedIn Maps visualization aesthetic — every participant a point, every cohort a cluster, drawn together by predicted emotional kinship.

### Layout

**Default view (zoomed all the way out):**
A dark canvas. 265 nodes arranged by force-directed layout. Each node is
colored by its cohort (four distinct hues — soft, not saturated). Edges (faint
lines) connect cross-cohort subjects with cosine similarity > 0.85.

**Mid-zoom:**
Cluster labels appear (*The Imaginers · 109 · movement and motor imagery*).
Hovering a node previews subject ID and dominant emotion.

**Close zoom (one node selected):**
The node expands into a panel showing:
- Subject ID, dataset, year, and task
- The emotion prediction distribution (small horizontal bar chart)
- The full generated draft, set in a serif body face, with persistent
  unreviewed/AI/not-testimony disclosure
- A "kin" sidebar: up to five other subjects across the constellation with the highest threshold-clearing predicted-emotion similarity to this one, with one-line links

**Filters / navigation:**
- By cohort (jump to a galaxy)
- By dominant predicted emotion (re-color all nodes by emotion instead of cohort — instantly reveals how, e.g., "tenderness" is distributed across the corpus)
- By model confidence (highlight low-confidence subjects: "the ones the model couldn't read")
- Random ("send me a stranger")

### Aesthetics

Dark background — black or near-black. Type: a contemporary serif for letters
and a quiet mono for metadata. Cohort colors are muted, not playground-bright.
The current implementation replaces the force simulation with a static,
keyboard-accessible participant navigator when
`prefers-reduced-motion: reduce` is active; the same navigator is also
available below the graph for every visitor.

### Tech stack recommendation

- **Frontend:** React + Next.js. Static site generation is fine — the data is fixed.
- **Visualization:** D3.js force layout, or `react-force-graph` for a less hand-rolled approach. For 265 nodes with a few thousand edges, performance is non-issue.
- **Hosting:** Vercel or Netlify. Static. Cheap to keep alive indefinitely.
- **Data store:** the entire corpus (subjects + letters + predictions) fits easily in a JSON file under 5 MB. No database needed.
- **Search:** client-side full-text via FlexSearch or Fuse.js.

### What the URL structure says

Routes that ship in v0.5 / v0.7:

```
letters-to-the-thousand.org/
  /                              ← the constellation (v0.5: react-force-graph-2d)
  /the-model                     ← public model card (v0.5; the project's confession)
  /about                         ← method, ethics, limits, opt-out (v0.7)
  /random                        ← a client-side random pick from corpus.json (v0.7)
  /uncertain                     ← subjects whose mean confidence is below 0.35 (v0.7)
  /emotions/<emotion>            ← subjects whose dominant emotion is the named one (v0.7; 9 pages)
  /counters                      ← cohort view + per-cohort citation
  /imaginers
  /listeners
  /lonely
  /counters/Subject00            ← single subject + letter + kin sidebar + distribution
  /imaginers/S001                ← bar chart + provenance + opt-out CTA; no waveform
  /listeners/sub-01
  /lonely/sub-01
```

Routes still planned for v0.9 (working contact form + audit log; the v0.7
web surface documents the manual opt-out contact path instead).

The `/the-model` page is critical. It is the project's confession. It says, in plain language, what the model is, what it was trained on, how well it works, and how badly it fails. Every claim made in every letter is downstream of that page. Honesty makes the séance possible.

---

## VII. Ethics & Acknowledgements

Even though all datasets are public, anonymized, and consented to for research use, this project deploys them in a use case the original participants did not contemplate. Several commitments are non-negotiable:

1. **Cite every original dataset properly.** Each cohort page lists the principal investigators, the institution, the original publication, and a link to the dataset. Their work made this possible.
2. **No re-identification, ever.** The project uses only the released anonymized data. No effort is ever made to triangulate identity.
3. **No invented biography.** The letters speculate about feeling, never about life. No fake names, no fake parents, no fake hometowns.
4. **Hedge every emotional claim.** The model is wrong often. The text must always know this.
5. **The model card is public.** Accuracy, training data, biases, and known failure modes are documented on the site.
6. **Sensitivity for charged cohorts.** The Lonely (who self-reported loneliness) is the only cohort that requires double-reading today; the rejected Recovered & the Well cohort is out of scope (see §III) and is preserved here only as a historical reminder that any future charged cohort will inherit this discipline.
7. **No monetization of subjects.** If the work is sold or exhibited commercially, the strangers' identifiers remain unobscured but never commodified — no merchandise per subject, no NFTs of individual brains.

---

## VIII. Phases & Timeline

A realistic build, assuming part-time work:

### Phase 1 — Foundation (weeks 1–4)
- Download and inventory all training and projection datasets
- Build unified preprocessing pipeline (Python: MNE-Python is the standard library)
- Reproduce a baseline emotion classifier on FACED; achieve published accuracy
- Document model card: methodology, accuracy, failure modes

### Phase 2 — Inference (weeks 5–6)
- Run inference across all projection datasets
- Generate per-subject prediction records (JSON)
- Compute cross-subject similarity matrix
- Build constellation data file

### Phase 3 — First volume (weeks 7–10)
- Pick the smallest eligible cohort first (The Listeners, 21 unique IDs) to debug the letter pipeline
- Write cohort voice guides
- Generate first letters; curate; iterate on prompt template
- Lock the editorial standard

### Phase 4 — Generation at scale (weeks 11–18)
- Generate all 265 currently eligible letters
- Curate (~66 hours of editorial work at ~15 minutes per letter — this is the bottleneck; see §V for the same figure)
- Final pass for tone consistency

### Phase 5 — Website build (weeks 14–20, overlapping)
- Build constellation visualization
- Build single-subject letter pages
- Build navigation, filters, model card page
- Beta with 5–10 readers

### Phase 6 — Launch (week 21+)
- Public release
- Optional: physical book edition (Vol. I — The Sleepers, etc.)
- Optional: gallery installation (envelopes-on-wall variant)
- Optional: daily newsletter ("a stranger a day for two years")

---

## IX. Three sample letters

To anchor the voice across cohorts.

These three sample letters are **historical sketches**. They predate the v0.1 rights/channel gates and the locked editorial contract, and they each contain at least one claim that the v3.0 design explicitly forbids (invented biography, banned emotion labels, unhedged assertions about task accuracy). They remain only as evidence of discarded directions and are not attached to generation. The current private preview uses the executable v1 editorial and voice contracts; generated drafts remain uncurated.

---

> **[HISTORICAL SKETCH — DO NOT COPY]** This letter addresses a Sleep-EDF subject from a cohort that was rejected at v0.1. The Sleep-EDF 037 sketch contains invented biography ("if you're still alive, you are old now"), an unanchored weekday ("that particular Tuesday"), and a sleep duration inferred from a summary statistic rather than from the committed recording metadata. **None of those claims belong in the project's letters.** The voice cadence is the only thing worth borrowing.

**To Sleep-EDF Subject 037**, recorded somewhere in the Netherlands in 1989.

You slept for seven hours and forty-three minutes. A model trained thirty-five years later on Chinese university students watching short films believes that at 04:02 you felt a soft, undirected fear (certainty: 0.31). I don't know if you dreamt that morning. I don't know if you were alone in the bed. The electrodes were on your scalp. The lab was probably cold. Somewhere in the building, someone was awake reading your night unfold on paper.

The model is consistent about you in one regard: across most of the night it could not decide what you were. Its confidence stayed low. Whatever you were doing in your sleep, you were doing it privately, and the algorithm — which has seen so many people watch so many sad clips so many times — knows when it cannot see you.

If you're still alive, you are old now. If you're not, this is for whoever you were on that particular Tuesday.

*— Subject 037*

---

> **[HISTORICAL SKETCH — DO NOT COPY]** This letter addresses a Counters subject using the correct subject-id format (`Subject 14`) but predicts the emotion **shame**, which is not one of the nine locked emotion classes (amusement, inspiration, joy, tenderness, anger, fear, disgust, sadness, neutral). It also references "your accuracy was within normal range", which is not in the locked subject metadata and is not a model output. v0.6 must not emit either claim.

**To EEGMAT Subject 14**, recorded in Kyiv, sometime before 2017, mid-subtraction.

You were trying to subtract 17 from a large number, again and again, under a clock. The model says you felt shame (0.42 confidence). The model is wrong about this — or rather, it is wrong in an interesting way. The shame it sees is almost certainly the cognitive strain of someone counting down by sevens while strangers measured their scalp. The body of a person doing math under observation looks, to this model, like the body of a person remembering something they would rather forget. There may be no difference. There may be every difference.

You probably did fine. The records show your accuracy was within normal range. Whatever you were feeling, you finished the task.

*— Subject 14*

---

> **[HISTORICAL SKETCH — DO NOT COPY]** This letter uses a `P-019` subject-id format that does not match the actual Loneliness EEG identifier pattern (which is `sub-XX` per the OpenNeuro path, see `web/lib/corpus.ts`). The closed-tense voice ("I want it to be the second thing") violates the *do not project your hopes onto the subject* clause. The `0.58 confidence` number is plausible but not from the committed v0.4 model-card v2.

**To Loneliness EEG Participant P-019**, recorded somewhere recent.

Before they put the electrodes on, they asked you a list of questions, and from your answers they assigned you a number. You scored, the file says, in the upper third. Then they showed you faces — flickering, repeating, emotional — and watched what your brain did each time a new one arrived.

The model, which was trained on people who were not asked about their loneliness beforehand, thinks you felt tenderness more than the others (0.58 confidence). I don't know what to do with this. Either the model is sentimentalizing you, or you really do meet faces with tenderness in spite of, or because of, what you told them about yourself. I want it to be the second thing. I want it to be the second thing for you. The honesty of this letter is that I cannot tell.

*— P-019*

---

## X. Open Questions

These are real and unresolved. Worth thinking about as you build:

1. **Should the letter writer be named?** **Resolved for the private preview.** Every draft records and displays its model provenance (`minimax/MiniMax-M3` through OpenCode); none is presented as anonymous human testimony.
2. **Should the model card pages live separately, or be embedded inside each letter?** A toggle ("show the math") might be the right answer.
3. **Should kin-edges be deterministic, or stochastic each visit?** **Resolved at v0.4** — the policy is deterministic and recorded in `docs/edge-policy.md` (cosine ≥ 0.85, at most five threshold-clearing kin, globally qualified endpoints, no self-edges, cross-cohort tie-break). Implemented in `pipeline/corpus/edges.py` and consumed by `web/components/Constellation.tsx`.
4. **Should there be a way for living participants (some of these datasets are recent) to claim their letter and respond, or opt out?** **Resolved for preview.** Every subject page and `/about` provide the takedown/correction contact `hello@aadrikas.space`; requests are handled before public release.
5. **Should the work end at the current 265, or grow as compatible datasets are released?** A "living archive" framing vs. a "fixed corpus" framing. Different art objects.

---

## XI. Required reading / viewing

A short list, not exhaustive:

- Edgar Lee Masters, *Spoon River Anthology* (1915)
- W.G. Sebald, *The Rings of Saturn* (1995) and *Austerlitz* (2001)
- Christian Boltanski, *Les Archives du Cœur* (ongoing) and *Personnes* (2010)
- Mimi Onuoha, *The Library of Missing Datasets*
- Refik Anadol, *Melting Memories* (2018) — for the pipeline
- Lisa Park, *Eunoia I & II* — for the philosophical scaffolding
- Rosalind Picard, *Affective Computing* (1997) — for the field's foundational text
- Koelstra et al. 2012 (DEAP paper)
- Chen et al. 2023 (FACED paper)
- Schalk et al. 2004 (BCI2000 / PhysioNet Motor Imagery paper)

---

## XII. Final note

This project succeeds or fails on one thing: whether the séance announces itself honestly. The instant any letter overclaims — invents a hometown, dramatizes a memory, treats the prediction as truth — the work becomes appropriation. The instant every letter hedges, cites, and admits its own machinery, the work becomes elegy.

The strangers are not yours. They were never yours. The dataset is yours. The model is yours. The letter is yours. The strangers are the room you are writing in.

Write carefully.
