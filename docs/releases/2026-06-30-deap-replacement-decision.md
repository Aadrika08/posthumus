# DEAP deferral and replacement review

Date: 2026-06-30

## Decision

DEAP is no longer a v0.1.0 release blocker. It remains registered as a deferred
cross-dataset validation candidate, but the v0.1 operator gate now requires:

- FACED, as the mandatory training source.
- Every eligible projection cohort with rights, inventory, compatibility, and
  manifest evidence already committed.

Do not tag `v0.1.0` until FACED is present, its manifest is committed, and the
strict release gate prints `RELEASE READY: YES`.

## Why DEAP was deferred

DEAP was only needed for the later v0.3 cross-dataset honesty test, not for the
v0.1 software contract or projection-cohort release. The official DEAP host was
unavailable during the 2026-06-30 audit. The archived official page confirms the
access workflow requires the signed EULA and emailed credentials, but the actual
preprocessed archive is not available from the archive without authorized
credentials.

Retaining DEAP as a v0.1 blocker would prevent a defensible FACED-first release
without adding scientific value to v0.1.

## Replacement candidate ranking

### 1. SEED-VII / SEED-V

Preferred replacement track.

Official BCMI/SJTU pages confirm that:

- SEED-VII contains 20 subjects, seven emotion categories, raw EEG `.cnt`
  files, DE features, subject metadata, emotion labels, trigger files, and a
  62-channel scalp montage file.
- SEED-V contains 16 subjects, five emotion categories, raw EEG `.cnt` files,
  DE features, subject metadata, emotion labels, and 62-channel EEG collection.
- Access is request-gated: applicants fill out the license agreement, upload it
  through the official apply page, and receive a download link/password after
  review.
- The current license text limits use to academic research and forbids dataset
  or portion redistribution except small portions for clarifying academic
  publications or presentations.
- The fetched license text names SEED, SEED-IV, SEED-VIG, SEED-V, SEED-GER,
  and SEED-FRA, but does not explicitly name SEED-VII. Because the site routes
  SEED-VII through the same apply/download flow, SEED-VII remains a preferred
  technical candidate, but its applicable terms must be confirmed before any
  rights `go` decision.

Fit:

- Stronger scientific fit than DEAP for the current pipeline because it has raw,
  high-density EEG and categorical emotion labels.
- SEED-VII has the closest class-space coverage to FACED among the checked
  alternatives.
- Needs a full rights decision before any local processing is marked go.

### 2. DEAP

Keep as deferred fallback if official access is restored and the EULA is
accepted by the account holder.

Fit:

- Useful for the original FACED-to-valence/arousal stress test.
- Weaker ontology fit than SEED-VII because it requires a 9-class emotion to
  valence/arousal mapping.
- Currently blocked by official-host availability and credentials.

### 3. DREAMER / AMIGOS

Not recommended as primary replacements.

Fit:

- These are closer to Emotiv-class 14-channel datasets, but that is not the
  same as the locked target montage. Important target electrodes such as C3/C4,
  P3/P4, and Fp1/Fp2 are not cleanly covered by that montage.
- DREAMER's official Figshare page returned a web challenge in this environment,
  so direct current metadata could not be verified here.
- AMIGOS is hosted under the same QMUL family as DEAP and failed TLS
  verification from this environment during the audit.

## Immediate next steps

1. Keep v0.1 FACED-first.
2. Ask the account holder to acquire FACED `Data.zip` from the official Synapse
   project and confirm local/internal processing rights.
3. Submit the official SEED application for SEED-VII first, SEED-V second.
4. After SEED access is granted, add it as a new registry entry with
   `release_required = false` until rights, inventory, channel compatibility,
   and manifest evidence are complete.
5. Update v0.3 model-card language from `FACED→DEAP` to
   `FACED→approved-replacement`.

## Sources checked

- FACED official project: `https://www.synapse.org/Synapse:syn50614194`
- DEAP official project: `https://www.eecs.qmul.ac.uk/mmv/datasets/deap/`
- DEAP archived access workflow:
  `https://web.archive.org/web/20111105084527/http://www.eecs.qmul.ac.uk/mmv/datasets/deap/download.html`
- SEED official project: `https://bcmi.sjtu.edu.cn/home/seed/`
- SEED official downloads/apply page:
  `https://bcmi.sjtu.edu.cn/home/seed/downloads.html`
- SEED-V official page:
  `https://bcmi.sjtu.edu.cn/home/seed/seed-v.html`
- SEED-VII official page:
  `https://bcmi.sjtu.edu.cn/home/seed/seed-vii.html`
