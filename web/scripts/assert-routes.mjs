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
const EXPECTED_SUBJECTS = 265;
const EXPECTED_COHORTS = ["counters", "imaginers", "listeners", "lonely"];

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
const missing = [];
const contractFailures = [];

if (subjects.length !== EXPECTED_SUBJECTS) {
  contractFailures.push(
    `expected ${EXPECTED_SUBJECTS} subjects in the committed preview corpus, found ${subjects.length}`,
  );
}
if (
  cohorts.length !== EXPECTED_COHORTS.length ||
  cohorts.some((cohort, index) => cohort !== EXPECTED_COHORTS[index])
) {
  contractFailures.push(
    `expected cohorts ${EXPECTED_COHORTS.join(", ")}, found ${cohorts.join(", ") || "none"}`,
  );
}

function routeFile(route) {
  // Next.js 16 static export produces `out/<route>.html` (or `out/index.html`
  // for root) and sometimes a sibling directory with __next/* chunks.
  if (route === "/" || route === "") {
    const root = join(outDir, "index.html");
    return existsSync(root) ? root : null;
  }
  const safe = route.replace(/^\//, "");
  const flat = join(outDir, `${safe}.html`);
  if (existsSync(flat)) return flat;
  const nested = join(outDir, safe, "index.html");
  return existsSync(nested) ? nested : null;
}

function exists(route) {
  return routeFile(route) !== null;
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
for (const emotion of EMOTIONS) {
  check(`/emotions/${emotion}`, `emotion:${emotion}`);
}

for (const cohort of cohorts) {
  check(`/${cohort}`, `cohort:${cohort}`);
}

let heldPages = 0;
for (const subject of subjects) {
  const route = posix.join("/", subject.cohort, subject.subject_id);
  check(route, `subject:${subject.subject_id}`);
  const outputFile = routeFile(route);
  if (!outputFile) continue;

  const page = readFileSync(outputFile, "utf-8").toLowerCase();
  // What must be true of every letter regardless of review state. "unreviewed"
  // was here until a human read all 265; asserting it now would require the
  // pages to state something false. What replaces it is narrower and still
  // holds: a machine wrote it, it is a draft, and it is not testimony.
  const requiredDisclosure = [
    "generated",
    "ai draft",
    "not participant testimony",
    "hello@aadrikas.space",
  ];
  for (const phrase of requiredDisclosure) {
    if (!page.includes(phrase)) {
      contractFailures.push(`${route}: missing required disclosure: ${phrase}`);
    }
  }
  for (const forbiddenPhrase of [
    "waveform",
    "forthcoming",
    "placeholder",
    "a letter will be written",
    // No longer true of any letter, so it must not appear anywhere.
    "unreviewed",
  ]) {
    if (page.includes(forbiddenPhrase)) {
      contractFailures.push(`${route}: contains forbidden placeholder copy: ${forbiddenPhrase}`);
    }
  }

  // The 22 flagged drafts are reviewed but not cleared. A page must never
  // assert both, and the split has to match the corpus rather than the copy.
  const held = page.includes("held for editorial repair");
  const claimsUncleared = page.includes("not cleared for publication");
  if (subject.letter?.publication_ready === true && (held || claimsUncleared)) {
    contractFailures.push(`${route}: cleared for publication but shows a hold`);
  }
  if (subject.letter?.publication_ready !== true && !claimsUncleared) {
    contractFailures.push(`${route}: not cleared for publication but does not say so`);
  }
  if (held) heldPages += 1;
}

const expectedHeld = subjects.filter(
  (subject) => subject.letter?.publication_ready !== true,
).length;
if (heldPages !== expectedHeld) {
  contractFailures.push(
    `expected ${expectedHeld} pages held for repair, found ${heldPages}`,
  );
}

if (missing.length > 0 || contractFailures.length > 0) {
  if (missing.length > 0) {
    console.error("missing routes:");
    for (const route of missing.slice(0, 20)) console.error(`  - ${route}`);
    if (missing.length > 20) console.error(`  ... and ${missing.length - 20} more`);
  }
  if (contractFailures.length > 0) {
    console.error("preview contract failures:");
    for (const failure of contractFailures.slice(0, 20)) console.error(`  - ${failure}`);
    if (contractFailures.length > 20) {
      console.error(`  ... and ${contractFailures.length - 20} more`);
    }
  }
  process.exit(1);
}

console.log(
  `static-export ok: 1 home + 1 /the-model + 1 /about + 1 /random + 1 /uncertain + ${EMOTIONS.length} emotion pages + ${cohorts.length} cohort listings + ${subjects.length} subject pages + ${edges.length} edges`,
);

if (process.env.LINT_CORPUS_SIZE !== undefined) {
  const expectedBytes = Number(process.env.LINT_CORPUS_SIZE);
  const actualBytes = readFileSync(publicCorpus).byteLength;
  if (actualBytes > expectedBytes) {
    console.error(`corpus json ${actualBytes}B exceeds budget ${expectedBytes}B`);
    process.exit(1);
  }
}
