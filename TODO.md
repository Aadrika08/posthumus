# Project TODO

Last updated: 2026-07-26

## Active private-preview release

- [x] Preserve the weak FACED model disclosure (0.1983 accuracy).
- [x] Carry EDF/BDF-header durations and recording IDs into corpus provenance.
- [x] Give every subject a globally unique `<cohort>/<subject_id>` corpus ID.
- [x] Rebuild deterministic edges against global IDs and validate edge/kin
  consistency.
- [x] Remove uncleared synthetic/derived waveform material from the web surface.
- [x] Implement OpenCode `1.18.5` + `minimax/MiniMax-M3` generation with the
  no-reasoning variant, checkpointing, retries, one repair pass, and audit
  records.
- [x] Implement deterministic input allowlists, letter QC, corpus-similarity
  checks, sanitized preview merge, and a locked publication path.
- [x] Add persistent generated/unreviewed/AI/not-testimony disclosure and
  `hello@aadrikas.space`.
- [x] Make reduced motion real and provide keyboard navigation.
- [x] Separate explicit fake-fixture CI from the committed 265-subject preview.
- [x] Generate all 265 drafts and record automated QC for every exact hash
  (243 clear; 22 explicitly queued for human repair).
- [x] Merge and commit the sanitized `web/public/corpus.json`.
- [x] Build all routes, run the release gate, and create the hashed local
  private-preview bundle.
- [x] Record final corpus/build hashes in
  `docs/releases/v1.0.0-private-preview.md`.

## External / post-preview work

- The user will configure and push the GitHub remote later.
- Hosting-level access control is not available locally. Until hosting is
  configured, distribute only the hashed local preview bundle through an
  access-controlled channel.
- Human review starts after bulk generation: all 265 exact text hashes need a
  primary reviewer; all 99 Lonely hashes need a distinct second reader.
- Public deployment remains locked until those approvals, final QC, takedown
  workflow verification, and explicit owner authorization are complete.
- Independent SEED/DEAP replacement validation remains deferred pending access
  and rights clearance.
