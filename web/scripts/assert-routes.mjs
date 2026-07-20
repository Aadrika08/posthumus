// Assert that the prerendered static export contains the routes expected by
// v0.5 of the roadmap (one home + /the-model + one cohort listing per cohort
// + one subject letter page per subject in the corpus).
//
// Exits with status 1 if any expectation fails.

import { existsSync, readFileSync } from "node:fs";
import { dirname, join, posix } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const outDir = join(here, "..", "out");
const publicCorpus = join(here, "..", "public", "corpus.json");

if (!existsSync(outDir)) {
  console.error(`missing ${outDir}; run \`npm run build\` first`);
  process.exit(1);
}

if (!existsSync(publicCorpus)) {
  console.error(`missing ${publicCorpus}; prebuild did not produce a corpus`);
  process.exit(1);
}

const corpus = JSON.parse(readFileSync(publicCorpus, "utf-8"));
const subjects = Array.isArray(corpus.subjects) ? corpus.subjects : [];
const edges = Array.isArray(corpus.edges) ? corpus.edges : [];
const cohorts = Array.from(new Set(subjects.map((subject) => subject.cohort))).sort();

const EMOTIONS = [
  "amusement",
  "inspiration",
  "joy",
  "tenderness",
  "anger",
  "fear",
  "disgust",
  "sadness",
  "neutral",
];
const presentEmotions = EMOTIONS.filter(
  (emotion) =>
    subjects.filter(
      (subject) => subject.prediction?.dominant_emotion === emotion,
    ).length > 0,
);

const missing = [];

function exists(route) {
  // Next.js 16 static export produces `out/<route>.html` (or `out/index.html`
  // for root) and sometimes a sibling directory with __next/* chunks.
  if (route === "/" || route === "") return existsSync(join(outDir, "index.html"));
  const safe = route.replace(/^\//, "");
  const flat = join(outDir, `${safe}.html`);
  if (existsSync(flat)) return true;
  const nested = join(outDir, safe, "index.html");
  return existsSync(nested);
}

function check(route, kind) {
  if (!exists(route)) {
    missing.push(`${kind}: ${route}`);
  }
}

check("/", "home");
check("/the-model", "the-model");
check("/about", "about");
check("/random", "random");
check("/uncertain", "uncertain");
for (const emotion of presentEmotions) {
  check(`/emotions/${emotion}`, `emotion:${emotion}`);
}

for (const cohort of cohorts) {
  check(`/${cohort}`, `cohort:${cohort}`);
}

for (const subject of subjects) {
  check(
    posix.join("/", subject.cohort, subject.subject_id),
    `subject:${subject.subject_id}`,
  );
}

if (missing.length > 0) {
  console.error("missing routes:");
  for (const route of missing.slice(0, 20)) console.error(`  - ${route}`);
  if (missing.length > 20) console.error(`  ... and ${missing.length - 20} more`);
  process.exit(1);
}

const extraCount = 4 + presentEmotions.length;
console.log(
  `static-export ok: 1 home + 1 /the-model + 1 /about + 1 /random + 1 /uncertain + ${presentEmotions.length} emotion pages + ${cohorts.length} cohort listings + ${subjects.length} subject pages + ${edges.length} edges`,
);
void extraCount;

if (process.env.LINT_CORPUS_SIZE !== undefined) {
  const expectedBytes = Number(process.env.LINT_CORPUS_SIZE);
  const actualBytes = readFileSync(publicCorpus).byteLength;
  if (actualBytes > expectedBytes) {
    console.error(`corpus json ${actualBytes}B exceeds budget ${expectedBytes}B`);
    process.exit(1);
  }
}
