// Regenerate the corpus JSON from the Python fixture so the web build is reproducible.
import { execSync } from "node:child_process";
import { existsSync } from "node:fs";

if (!existsSync("public/corpus.json")) {
  execSync(
    "cd .. && uv run python -c \"from pathlib import Path; from pipeline.corpus.fixtures.fake_corpus import write_fake_corpus; write_fake_corpus(Path('web/public/corpus.json'))\"",
    { stdio: "inherit" }
  );
}
console.log("corpus.json ready");
