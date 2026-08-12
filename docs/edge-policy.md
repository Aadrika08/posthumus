# Edge policy

How the archive decides that two strangers are kin.

**Decided** 2026-07-04, at the v0.4 → v0.5 hand-off. Unchanged since.
Implemented in `pipeline/corpus/edges.py`; rendered on `/the-model`.

## What an edge is

Nothing about these people is compared directly. The only thing the archive
knows about a participant is the nine-dimensional probability distribution the
classifier produced for them, so an edge compares *those* — one guess against
another guess.

An edge therefore asserts: **the model was confused about these two people in
the same way.** It is not a claim that they are alike.

## The rules

- **Threshold.** Cosine similarity ≥ 0.85 between two subjects' nine-dimensional
  prediction distributions. Below that, no edge exists.
- **Ceiling.** Each subject nominates at most its five strongest
  threshold-clearing candidates. The persisted edge set is the undirected union
  of those nominations; the rendered kin list is capped at five.
- **No quota filling.** A subject with fewer than five candidates above the
  threshold keeps the honest shorter list. No weaker edge is ever invented to
  round the number up. One participant — `lonely/sub-37` — has no edges at all,
  and the archive says so rather than manufacturing one.
- **Ordering.** By similarity descending, then by global corpus ID ascending, so
  the output is deterministic.
- **Edge identity.** `edge_id = "{low_id}--{high_id}"` over the lexically sorted
  endpoint corpus IDs. Qualified IDs are required because raw subject IDs
  collide across cohorts, and sorted IDs keep the corpus JSON diffable.
- **No self-edges.** The assembler drops them with a warning.
- **Stable skip.** Subjects whose distribution is all-zero or perfectly uniform
  are excluded from the candidate pool with a warning, so their low
  `mean_confidence` is preserved rather than laundered into a false edge.
- **Cohort tie-break.** When two candidates tie on similarity and ordering, the
  cross-cohort edge wins. This only affects exact ties; ordinary sorting already
  produces far more cross-cohort edges than within-cohort ones.

## What this produces

| | |
|---|---:|
| Edges | 910 |
| Nodes with at least one edge | 264 of 265 |
| Similarity range | 0.850 – 0.998 |
| Cross-cohort share | 43% |
| Mean degree | 6.9 |

## The caveat that matters

Cosine similarity on a nine-simplex where `neutral` and `tenderness` are the
dominant prediction for 153 of 265 subjects produces a graph that is **close to
a clique in disguise**. The 0.85 threshold is the only thing holding it at 910
edges rather than tens of thousands.

Anything built on this graph — layout, clustering, community detection — must be
validated against that fact rather than assuming the structure is meaningful.
The web layer's spatial layout does exactly this: it runs a force-directed
embedding first, measures whether the result collapsed, and falls back to a
stress-majorised embedding when it has. See `web/lib/layout.ts`.

## Out of scope

- A manual "kin of N" override at the UI level. Reserved for the opt-out
  workflow.
- Revealing projection-cohort edges without the domain limits alongside them.
  The limits are published in [`model-card.md`](model-card.md); the edges are
  never shown without them.
