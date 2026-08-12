import { readFileSync } from "node:fs";
import { join } from "node:path";

import DotMeter from "@/components/DotMeter";

const DOCS = join(process.cwd(), "..", "docs");

// Reported in docs/model-card.md, leave-one-subject-out over 123 FACED subjects.
const ACCURACY = 0.198;
const CHANCE = 0.111;

export const metadata = {
  title: "The model",
};

function readDoc(filename: string): string {
  return readFileSync(join(DOCS, filename), "utf-8");
}

function renderMarkdown(source: string): string {
  const escape = (value: string) =>
    value.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const lines = source.split("\n");
  const rendered: string[] = [];
  let inList = false;
  let inCode = false;
  let inTable = false;
  let tableRows: string[][] = [];

  const closeList = () => {
    if (inList) {
      rendered.push("</ul>");
      inList = false;
    }
  };
  const closeTable = () => {
    if (inTable) {
      rendered.push("</table>");
      inTable = false;
      tableRows = [];
    }
  };
  const closeCode = () => {
    if (inCode) {
      rendered.push("</pre>");
      inCode = false;
    }
  };

  for (const rawLine of lines) {
    const line = rawLine;
    if (line.startsWith("```")) {
      if (inCode) {
        closeCode();
      } else {
        closeList();
        closeTable();
        // .prose pre scrolls horizontally, and a scrollable region has to be
        // reachable by keyboard or there is no way to read past the overflow
        // without a mouse. axe flags this as serious.
        rendered.push('<pre tabindex="0">');
        inCode = true;
      }
      continue;
    }
    if (inCode) {
      rendered.push(escape(line));
      continue;
    }
    if (line.startsWith("|") && line.endsWith("|")) {
      const cells = line.slice(1, -1).split("|").map((cell) => cell.trim());
      if (cells.every((cell) => /^-+$/.test(cell))) {
        continue;
      }
      if (!inTable) {
        closeList();
        rendered.push("<table>");
        rendered.push("<thead><tr>");
        cells.forEach((cell) =>
          rendered.push(`<th>${escape(cell)}</th>`),
        );
        rendered.push("</tr></thead><tbody>");
        inTable = true;
      } else {
        rendered.push("<tr>");
        cells.forEach((cell) =>
          rendered.push(`<td>${escape(cell)}</td>`),
        );
        rendered.push("</tr>");
      }
      continue;
    } else if (inTable) {
      closeTable();
    }
    if (line.startsWith("# ")) {
      closeList();
      rendered.push(`<h2>${escape(line.slice(2))}</h2>`);
    } else if (line.startsWith("## ")) {
      closeList();
      rendered.push(`<h3>${escape(line.slice(3))}</h3>`);
    } else if (line.startsWith("- ")) {
      if (!inList) {
        rendered.push("<ul>");
        inList = true;
      }
      rendered.push(`<li>${escape(line.slice(2))}</li>`);
    } else if (line.trim() === "") {
      closeList();
    } else {
      closeList();
      rendered.push(`<p>${escape(line)}</p>`);
    }
  }
  closeList();
  closeTable();
  closeCode();
  return rendered.join("\n");
}

export function generateStaticParams() {
  return [{}];
}

export default function TheModelPage() {
  // The authored documents, not the generated ones. Metrics reported here are
  // quoted from pipeline/artifacts/model-card-generated.md, which the training
  // run writes and must never be hand-edited.
  const modelCard = readDoc("model-card.md");
  const edgePolicy = readDoc("edge-policy.md");

  return (
    <main className="shell" id="main">
      <section className="section--flush">
        <p className="tag">The project&apos;s confession · model card</p>
        <h1 className="head head--sm">The machine that tried to read them</h1>
        <p className="lede">
          Every letter is downstream of this model. The full card is reproduced
          below, unedited, from the same document the repository ships.
        </p>
      </section>

      {/* The headline number, counted out rather than plotted: a hundred
          guesses, and how few of them land. */}
      <section className="section--tight" aria-label="Accuracy against chance">
        <p className="meter meter--lead">
          <span className="meter__label">Accuracy</span>
          <span className="meter__dots">
            <DotMeter value={ACCURACY} />
          </span>
          <span className="meter__value">{ACCURACY.toFixed(3)}</span>
        </p>
        <p className="meter">
          <span className="meter__label">Chance</span>
          <span className="meter__dots">
            <DotMeter value={CHANCE} />
          </span>
          <span className="meter__value">{CHANCE.toFixed(3)}</span>
        </p>
        {/* The one thing the rendered document cannot do: show the margin at a
            glance. Counted out in dots rather than plotted, so the reader can
            check it rather than trust it. The card carries the numbers. */}
        <p className="tag tag--spaced">
          One dot per guess in a hundred, over nine classes.
        </p>
      </section>

      {/* Both documents title themselves with their own heading, so neither a
          label above them nor an aria-label is added — either would announce
          the same words twice before the content that carries them. */}
      <section className="section prose">
        <div dangerouslySetInnerHTML={{ __html: renderMarkdown(modelCard) }} />
      </section>

      <section className="section prose">
        <div dangerouslySetInnerHTML={{ __html: renderMarkdown(edgePolicy) }} />
      </section>
    </main>
  );
}
