import Link from "next/link";

import DistributionChart from "@/components/DistributionChart";
import KinSidebar from "@/components/KinSidebar";
import { loadCorpus } from "@/lib/corpus";

export function generateStaticParams() {
  return loadCorpus().subjects.map((s) => ({
    cohort: s.cohort,
    id: s.subject_id,
  }));
}

const LOW_CONFIDENCE_THRESHOLD = 0.35;

export default async function LetterPage({
  params,
}: {
  params: Promise<{ cohort: string; id: string }>;
}) {
  const { cohort, id } = await params;
  const corpus = loadCorpus();
  const subject = corpus.subjects.find(
    (s) => s.cohort === cohort && s.subject_id === id,
  );

  if (!subject) {
    return (
      <main style={{ padding: 40, maxWidth: 640, margin: "0 auto" }}>
        <h1>Not found.</h1>
        <p style={{ color: "#888" }}>
          No participant <code>{id}</code> in cohort <code>{cohort}</code>.
        </p>
        <Link href="/" style={{ color: "#9fc" }}>
          ← Back to the constellation
        </Link>
      </main>
    );
  }

  const prediction = subject.prediction;
  const isLowConfidence =
    prediction !== undefined &&
    prediction.mean_confidence < LOW_CONFIDENCE_THRESHOLD;

  return (
    <main
      style={{
        padding: "32px 24px",
        maxWidth: 960,
        margin: "0 auto",
        display: "grid",
        gridTemplateColumns: "minmax(0, 2fr) minmax(220px, 1fr)",
        gap: 24,
      }}
    >
      <article>
        <p
          style={{
            color: "#9aa",
            fontFamily: "monospace",
            margin: "0 0 4px",
          }}
        >
          <Link href="/" style={{ color: "#9aa" }}>
            constellation
          </Link>{" "}
          /{" "}
          <Link href={`/${cohort}`} style={{ color: "#9aa" }}>
            {cohort}
          </Link>{" "}
          / {id}
        </p>
        <h1 style={{ margin: "0 0 4px" }}>{id}</h1>
        <p
          style={{
            margin: "0 0 16px",
            color: "#bcb",
            fontFamily: "Georgia, serif",
            fontStyle: "italic",
          }}
        >
          {subject.dataset} · {subject.year ?? "year unknown"} · {subject.task}
        </p>

        <section
          aria-label="Private preview disclosure"
          style={{
            background: "#1b1620",
            border: "1px solid #725b83",
            borderLeft: "4px solid #caa6ff",
            borderRadius: 4,
            color: "#ece2f5",
            margin: "0 0 24px",
            padding: "12px 16px",
          }}
        >
          <strong>Private preview — generated, unreviewed AI draft.</strong>
          <p style={{ margin: "6px 0 0", lineHeight: 1.5 }}>
            This is not participant testimony and is not publication-ready. To
            request withdrawal or correction, contact{" "}
            <a href="mailto:hello@aadrikas.space" style={{ color: "#d9c2ff" }}>
              hello@aadrikas.space
            </a>
            .
          </p>
        </section>

        {subject.citation && (
          <section
            style={{
              background: "#101010",
              padding: "12px 16px",
              borderLeft: "2px solid #444",
              color: "#888",
              fontSize: "0.85rem",
              margin: "0 0 24px",
            }}
          >
            {subject.citation.pi}, {subject.citation.institution}.{" "}
            {subject.citation.publication}.{" "}
            <Link
              href={subject.citation.dataset_url}
              style={{ color: "#9fc" }}
              rel="noopener noreferrer"
              target="_blank"
            >
              {subject.citation.dataset_url}
            </Link>{" "}
            — {subject.citation.license}
          </section>
        )}

        {prediction && (
          <section
            aria-label="Model prediction"
            style={{
              background: "#101010",
              padding: 16,
              border: "1px solid #2c2c2c",
              borderRadius: 4,
              margin: "0 0 24px",
            }}
          >
            <h2
              style={{
                margin: "0 0 4px",
                fontSize: "1.05rem",
                color: "#bcb",
              }}
            >
              Model prediction
            </h2>
            <p
              style={{
                margin: "0 0 8px",
                fontFamily: "Georgia, serif",
                color: isLowConfidence ? "#caa6ff" : "#9fc",
              }}
            >
              dominant: <strong>{prediction.dominant_emotion}</strong> at{" "}
              {(prediction.mean_confidence * 100).toFixed(1)}% mean confidence
              {isLowConfidence && (
                <span style={{ color: "#888" }}> · uncertain</span>
              )}
            </p>
            <DistributionChart
              distribution={prediction.distribution}
              dominant={prediction.dominant_emotion}
            />
          </section>
        )}

        <section
          aria-label="Letter"
          style={{
            background: "#0e0e0e",
            padding: 24,
            border: "1px solid #2c2c2c",
            borderRadius: 4,
            margin: "0 0 24px",
            fontFamily: "Georgia, serif",
            fontSize: "1.05rem",
            lineHeight: 1.7,
            color: "#dadada",
          }}
        >
          {subject.letter?.draft_text ? (
            <>
              {subject.letter.qc_result?.passed === false && (
                <div
                  role="status"
                  style={{
                    background: "#2a1b0e",
                    border: "1px solid #a86f32",
                    borderRadius: 4,
                    color: "#ffd8ad",
                    fontFamily: "system-ui, sans-serif",
                    fontSize: "0.9rem",
                    marginBottom: 18,
                    padding: "10px 12px",
                  }}
                >
                  <strong>Needs human editorial repair.</strong> Automated checks
                  flagged: {subject.letter.qc_result.errors?.join("; ")}. This
                  draft cannot advance to publication in its current form.
                </div>
              )}
              <p style={{ whiteSpace: "pre-wrap", marginTop: 0 }}>
                {subject.letter.draft_text}
              </p>
              <p
                style={{
                  fontFamily: "monospace",
                  color: "#aaa",
                  fontSize: "0.78rem",
                  marginTop: 16,
                }}
              >
                generated draft · unreviewed · AI/model: {subject.letter.model_version ?? "recorded in preview provenance"}
                {subject.letter.text_sha256 && ` · hash: ${subject.letter.text_sha256}`}
              </p>
            </>
          ) : (
            <>
              <p style={{ marginTop: 0 }}>
                No generated draft is available for this participant yet.
              </p>
              <p style={{ color: "#888", fontStyle: "italic" }}>
                This private preview remains explicitly unreviewed and does
                not speak for the participant.
              </p>
            </>
          )}
          {subject.letter && (
            <p
              style={{
                fontFamily: "monospace",
                color: "#888",
                fontSize: "0.78rem",
                marginTop: 16,
              }}
            >
              letter status: {subject.letter.status} · review status:{" "}
              {subject.letter.reviewed ? "reviewed" : "unreviewed"}
            </p>
          )}
        </section>

        <nav
          aria-label="Subject footer"
          style={{
            borderTop: "1px solid #2c2c2c",
            paddingTop: 16,
            color: "#888",
            fontFamily: "monospace",
            fontSize: "0.85rem",
          }}
        >
          <p style={{ margin: "0 0 4px" }}>
            <Link href="/the-model" style={{ color: "#9fc" }}>
              /the-model
            </Link>{" "}
            — what the model is and isn&apos;t
          </p>
          <p style={{ margin: "0 0 4px" }}>
            <Link href={`/${cohort}`} style={{ color: "#9fc" }}>
              /{cohort}
            </Link>{" "}
            — the rest of this cohort
          </p>
          <p style={{ margin: "0 0 4px" }}>
            <Link href="/about" style={{ color: "#9fc" }}>
              /about
            </Link>{" "}
            — method, ethics, opt-out
          </p>
        </nav>
      </article>

      <aside
        style={{
          display: "flex",
          flexDirection: "column",
          gap: 16,
          minWidth: 0,
        }}
      >
        <KinSidebar
          subjectId={subject.subject_id}
          topKin={subject.top_kin ?? []}
        />
        <section
          aria-label="Provenance"
          style={{
            background: "#0e0e0e",
            border: "1px solid #222",
            borderRadius: 4,
            padding: 16,
            fontFamily: "monospace",
            fontSize: "0.78rem",
            color: "#888",
            lineHeight: 1.5,
          }}
        >
          <strong style={{ color: "#bcb", fontFamily: "Georgia, serif" }}>
            Provenance
          </strong>
          <dl style={{ margin: "8px 0 0" }}>
            <dt>subject_id_strategy</dt>
            <dd style={{ margin: "0 0 6px", color: "#dadada" }}>
              {String(
                (subject.provenance as Record<string, unknown>)
                  .subject_id_strategy ?? "unknown",
              )}
            </dd>
            <dt>dataset</dt>
            <dd style={{ margin: "0 0 6px", color: "#dadada" }}>
              {String(
                (subject.provenance as Record<string, unknown>).dataset ??
                  "unknown",
              )}
            </dd>
            <dt>source recordings</dt>
            <dd style={{ margin: "0 0 6px", color: "#dadada" }}>
              {Array.isArray(
                (subject.provenance as Record<string, unknown>).source_recordings,
              )
                ? (
                    (subject.provenance as Record<string, unknown>)
                      .source_recordings as string[]
                  ).join(", ")
                : "unknown"}
            </dd>
            <dt>channel_policy</dt>
            <dd style={{ margin: "0 0 6px", color: "#dadada" }}>
              {String(
                (subject.provenance as Record<string, unknown>)
                  .channel_policy ?? "unknown",
              )}
            </dd>
          </dl>
        </section>
        <section
          aria-label="Opt-out"
          style={{
            background: "#0e0e0e",
            border: "1px solid #222",
            borderRadius: 4,
            padding: 16,
            fontSize: "0.85rem",
            color: "#888",
            lineHeight: 1.6,
          }}
        >
          <strong style={{ color: "#bcb", fontFamily: "Georgia, serif" }}>
            Claim or opt out
          </strong>
          <p style={{ margin: "6px 0 0" }}>
            If you are the participant behind {id} (or a person authorised to
            act on their behalf) and you would like this page withdrawn or
            corrected, email{" "}
            <a href="mailto:hello@aadrikas.space" style={{ color: "#9fc" }}>
              hello@aadrikas.space
            </a>
            . Takedowns are honoured before publication.
          </p>
        </section>
      </aside>
    </main>
  );
}
