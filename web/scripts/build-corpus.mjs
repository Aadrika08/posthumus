// Build the prerendered web corpus JSON.
//
// Strategy:
//   1. If `web/public/corpus.json` already exists, leave it alone so the build
//      remains reproducible and no network / Python is required on CI.
//   2. Otherwise, prefer the local edged corpus at
//      `pipeline/corpus/out/v0.4.0/edged-corpus.json` (subjects + edges + kin
//      lists, written by `python -m pipeline.cli.v04_close --with-edges`).
//   3. Fall back to the 3-subject fake corpus so fresh clones still build.

import { execSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const publicDir = join(here, "..", "public");
const target = join(publicDir, "corpus.json");

mkdirSync(publicDir, { recursive: true });

if (existsSync(target)) {
  console.log("corpus.json already present, leaving untouched");
  process.exit(0);
}

const repoRoot = join(here, "..", "..");
const edged = join(repoRoot, "pipeline", "corpus", "out", "v0.4.0", "edged-corpus.json");
const unedged = join(repoRoot, "pipeline", "corpus", "out", "v0.4.0", "corpus.json");

if (existsSync(edged)) {
  copyFileSync(edged, target);
  console.log(`copied ${edged} -> ${target}`);
  process.exit(0);
}

if (existsSync(unedged)) {
  copyFileSync(unedged, target);
  console.log(`copied ${unedged} -> ${target}`);
  process.exit(0);
}

console.warn(
  "no real v0.4 corpus found; running pipeline.corpus.fixtures.fake_corpus to satisfy the build",
);
execSync(
  `cd "${repoRoot}" && uv run python -c "from pathlib import Path; from pipeline.corpus.fixtures.fake_corpus import write_fake_corpus; write_fake_corpus(Path('${target}'))"`,
  { stdio: "inherit" },
);
console.log("corpus.json ready");
