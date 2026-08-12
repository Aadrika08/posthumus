// Build the prerendered web corpus JSON.
//
// Preview/release builds consume only the committed 265-subject preview corpus.
// A fake corpus is available solely for an explicit fixture-mode CI job.

import { execFileSync, execSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const publicDir = join(here, "..", "public");
const target = join(publicDir, "corpus.json");
const repoRoot = join(here, "..", "..");
const mode = process.env.CORPUS_MODE ?? "preview";

mkdirSync(publicDir, { recursive: true });

if (mode === "fixture") {
  console.warn("CORPUS_MODE=fixture: generating an intentionally fake corpus");
  execSync(
    `cd "${repoRoot}" && uv run python -c "from pathlib import Path; from pipeline.corpus.fixtures.fake_corpus import write_fake_corpus; write_fake_corpus(Path('${target}'))"`,
    { stdio: "inherit" },
  );
  console.log("fixture corpus.json ready");
  process.exit(0);
}

if (mode !== "preview") {
  console.error(`unsupported CORPUS_MODE=${JSON.stringify(mode)}; use preview or fixture`);
  process.exit(1);
}

if (!existsSync(target)) {
  console.error(
    "missing committed web/public/corpus.json; preview builds never assemble or fall back to a fixture",
  );
  process.exit(1);
}

try {
  execFileSync("git", ["ls-files", "--error-unmatch", "web/public/corpus.json"], {
    cwd: repoRoot,
    stdio: "ignore",
  });
} catch {
  console.error(
    "web/public/corpus.json must be tracked in git for a preview build; use CORPUS_MODE=fixture only for fixture tests",
  );
  process.exit(1);
}

let corpus;
try {
  corpus = JSON.parse(readFileSync(target, "utf-8"));
} catch (error) {
  console.error(`could not parse committed preview corpus: ${error.message}`);
  process.exit(1);
}

if (!Array.isArray(corpus.subjects) || corpus.subjects.length !== 265) {
  console.error("committed preview corpus must contain exactly 265 subjects");
  process.exit(1);
}
if (!Array.isArray(corpus.edges)) {
  console.error("committed preview corpus must contain an edges array");
  process.exit(1);
}
if (corpus.schema_version !== "1.1.0") {
  console.error(`committed preview corpus must use schema 1.1.0, found ${corpus.schema_version}`);
  process.exit(1);
}

const seenCorpusIds = new Set();
const previewFailures = [];
for (const subject of corpus.subjects) {
  const expectedCorpusId = `${subject.cohort}/${subject.subject_id}`;
  if (subject.corpus_id !== expectedCorpusId) {
    previewFailures.push(
      `${expectedCorpusId}: corpus_id is ${JSON.stringify(subject.corpus_id)}`,
    );
  }
  if (seenCorpusIds.has(subject.corpus_id)) {
    previewFailures.push(`${subject.corpus_id}: duplicate corpus_id`);
  }
  seenCorpusIds.add(subject.corpus_id);
  const letter = subject.letter;
  // The review state a letter is allowed to be in. `generated` must still be
  // unreviewed; once a human has read it the status carries which reads
  // happened, and the schema's `published` is reserved for actual deployment.
  const reviewedStatuses = new Set(["curated", "double-read"]);
  const statusAgreesWithReview =
    (letter?.status === "generated" && letter.reviewed === false) ||
    (reviewedStatuses.has(letter?.status) && letter.reviewed === true);
  if (
    !letter ||
    !statusAgreesWithReview ||
    typeof letter.draft_text !== "string" ||
    letter.draft_text.length === 0 ||
    !/^[0-9a-f]{64}$/.test(letter.text_sha256 ?? "") ||
    typeof letter.publication_ready !== "boolean" ||
    typeof letter.qc_result?.passed !== "boolean" ||
    (letter.qc_result.passed === false &&
      (!Array.isArray(letter.qc_result.errors) ||
        letter.qc_result.errors.length === 0 ||
        letter.qc_result.errors.some(
          (error) => typeof error !== "string" || error.length === 0,
        )))
  ) {
    previewFailures.push(`${expectedCorpusId}: incomplete or unsafe letter`);
  }
  // The gate that matters most: a draft the automated checks rejected can
  // never be marked cleared for publication, whatever a merge claims. A human
  // approving it records that they read it, not that the finding went away.
  if (
    letter?.publication_ready === true &&
    (letter.reviewed !== true || letter.qc_result?.passed !== true)
  ) {
    previewFailures.push(
      `${expectedCorpusId}: marked publication-ready without review and a passing check`,
    );
  }
  if ("waveform_ref" in subject || "source_recordings" in (subject.provenance ?? {})) {
    previewFailures.push(`${expectedCorpusId}: restricted source/waveform metadata leaked`);
  }
}
if (previewFailures.length > 0) {
  console.error("committed preview corpus failed the private-preview contract:");
  for (const failure of previewFailures.slice(0, 20)) console.error(`  - ${failure}`);
  if (previewFailures.length > 20) {
    console.error(`  ... and ${previewFailures.length - 20} more`);
  }
  process.exit(1);
}

console.log("committed 265-subject preview corpus ready");
