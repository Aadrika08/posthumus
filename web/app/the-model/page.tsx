import { readFileSync } from "node:fs";
import { join } from "node:path";

const DOCS = join(process.cwd(), "..", "docs", "releases");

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
        rendered.push("<pre>");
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
        rendered.push('<table style="width:100%;border-collapse:collapse;margin:12px 0;color:#cfcfcf;">');
        rendered.push("<thead><tr>");
        cells.forEach((cell) =>
          rendered.push(`<th style="text-align:left;padding:6px 8px;border-bottom:1px solid #444;">${escape(cell)}</th>`),
        );
        rendered.push("</tr></thead><tbody>");
        inTable = true;
      } else {
        rendered.push("<tr>");
        cells.forEach((cell) =>
          rendered.push(`<td style="padding:6px 8px;border-bottom:1px solid #333;">${escape(cell)}</td>`),
        );
        rendered.push("</tr>");
      }
      continue;
    } else if (inTable) {
      closeTable();
    }
    if (line.startsWith("# ")) {
      closeList();
      rendered.push(`<h2 style="margin-top:32px;">${escape(line.slice(2))}</h2>`);
    } else if (line.startsWith("## ")) {
      closeList();
      rendered.push(`<h3 style="margin-top:24px;">${escape(line.slice(3))}</h3>`);
    } else if (line.startsWith("- ")) {
      if (!inList) {
        rendered.push('<ul style="line-height:1.6;">');
        inList = true;
      }
      rendered.push(`<li>${escape(line.slice(2))}</li>`);
    } else if (line.trim() === "") {
      closeList();
    } else {
      closeList();
      rendered.push(`<p style="line-height:1.6;">${escape(line)}</p>`);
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
  const cardV1 = readDoc("v0.3.0-model-card.md");
  const cardV2 = readDoc("v0.4.0-model-card-v2.md");
  const edgePolicy = readDoc("v0.4.0-edge-policy.md");

  return (
    <main style={{ padding: "40px 24px", maxWidth: 720, margin: "0 auto" }}>
      <p style={{ color: "#9aa", fontFamily: "monospace", marginBottom: 4 }}>
        confession / model
      </p>
      <h1 style={{ marginTop: 0 }}>The Model</h1>
      <p style={{ color: "#bcb", lineHeight: 1.6 }}>
        Every letter on this site is downstream of the model card on this page.
        The card names the training data, the evaluation, the known limits, and
        the projection-domain dispositions the work relies on. Read it before
        you read anything else.
      </p>

      <section
        style={{
          background: "#111",
          padding: "24px",
          borderRadius: 4,
          border: "1px solid #2c2c2c",
        }}
        dangerouslySetInnerHTML={{ __html: renderMarkdown(cardV2) }}
      />

      <section
        style={{
          marginTop: 32,
          background: "#0e0e0e",
          padding: "24px",
          borderRadius: 4,
          border: "1px solid #222",
        }}
        dangerouslySetInnerHTML={{ __html: renderMarkdown(cardV1) }}
      />

      <section
        style={{
          marginTop: 32,
          background: "#0e0e0e",
          padding: "20px",
          borderRadius: 4,
          border: "1px solid #222",
        }}
        dangerouslySetInnerHTML={{ __html: renderMarkdown(edgePolicy) }}
      />
    </main>
  );
}
