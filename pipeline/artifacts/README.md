# Generated artifacts

**Every file in this directory is machine-written. Do not hand-edit any of
them** — the next pipeline run will overwrite your changes without warning, and
one of them is verified by checksum at runtime.

| File | Written by | Read by |
|---|---|---|
| `model-bundle-manifest.json` | `pipeline.model.train_faced` | **`pipeline.inference.run`** — verifies the local model bundle's SHA-256 before loading it |
| `model-card-generated.md` | `pipeline.model.train_faced` | humans; its numbers are quoted in `docs/model-card.md` |
| `label-audit.md` | `pipeline.model.audit_faced_labels` | humans |
| `domain-diagnostics.json` | `pipeline.inference.diagnostics` | humans; quoted in `docs/model-card.md` |

```bash
uv run python -m pipeline.model.train_faced        # manifest + generated card
uv run python -m pipeline.model.audit_faced_labels # label audit
uv run python -m pipeline.inference.diagnostics    # domain diagnostics
```

These are committed on purpose. `model-bundle-manifest.json` **must** be, because
the model bundle itself (`pipeline/model_bundle/`) is gitignored and
un-redistributable: the manifest is the only committed evidence of what that
bundle contains, which dependency versions produced it, and what it scored.

The authored documentation that interprets these files lives in
[`docs/`](../../docs/) — start with [`docs/model-card.md`](../../docs/model-card.md).
