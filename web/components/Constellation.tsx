"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import type { ComponentType } from "react";
import { useEffect, useMemo, useState } from "react";

import type { Corpus } from "@/lib/corpus";

type GraphNode = {
  id: string;
  subjectId: string;
  cohort: string;
  dominant: string | null;
  confidence: number;
  color: string;
  x?: number;
  y?: number;
};

type GraphLink = {
  source: string;
  target: string;
  similarity: number;
  edgeId: string;
};

const COHORT_COLORS: Record<string, string> = {
  counters: "#b8c7ff",
  imaginers: "#ffd29a",
  listeners: "#caa6ff",
  lonely: "#9fe5d4",
};

interface ConstellationProps {
  corpus: Corpus;
}

const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), {
  ssr: false,
  loading: () => (
    <div
      style={{
        width: "100%",
        height: "70vh",
        minHeight: 480,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        color: "#666",
        fontFamily: "Georgia, serif",
      }}
    >
      Loading constellation…
    </div>
  ),
}) as unknown as ComponentType<Record<string, unknown>>;

function SubjectNavigation({ nodes }: { nodes: GraphNode[] }) {
  return (
    <details
      style={{
        background: "#101010",
        border: "1px solid #2c2c2c",
        borderRadius: 4,
        marginTop: 16,
        padding: 12,
      }}
    >
      <summary style={{ cursor: "pointer", color: "#bcb" }}>
        Browse all {nodes.length} participants by keyboard
      </summary>
      <ul
        style={{
          columnCount: 2,
          columnGap: 24,
          listStyle: "none",
          margin: "12px 0 0",
          maxHeight: 360,
          overflowY: "auto",
          padding: 0,
        }}
      >
        {nodes.map((node) => (
          <li key={node.id} style={{ breakInside: "avoid", padding: "3px 0" }}>
            <Link href={`/${node.cohort}/${node.subjectId}`} style={{ color: "#9fc" }}>
              {node.cohort}/{node.subjectId}
            </Link>
          </li>
        ))}
      </ul>
    </details>
  );
}

export default function Constellation({ corpus }: ConstellationProps) {
  const [prefersReducedMotion, setPrefersReducedMotion] = useState<boolean | null>(null);
  const nodes = useMemo<GraphNode[]>(
    () =>
      corpus.subjects.map((subject) => ({
        id: subject.corpus_id,
        subjectId: subject.subject_id,
        cohort: subject.cohort,
        dominant: subject.prediction?.dominant_emotion ?? null,
        confidence: subject.prediction?.mean_confidence ?? 0,
        color: COHORT_COLORS[subject.cohort] ?? "#bbbbbb",
      })),
    [corpus.subjects],
  );
  const links = useMemo<GraphLink[]>(
    () =>
      corpus.edges.map((edge) => ({
        source: edge.source,
        target: edge.target,
        similarity: edge.similarity,
        edgeId: edge.edge_id,
      })),
    [corpus.edges],
  );

  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const updatePreference = () => setPrefersReducedMotion(query.matches);
    updatePreference();
    query.addEventListener("change", updatePreference);
    return () => query.removeEventListener("change", updatePreference);
  }, []);

  const isBrowser = typeof window !== "undefined";

  if (prefersReducedMotion === null) {
    return (
      <section aria-label="Constellation loading" style={{ minHeight: 160 }}>
        Checking motion preference…
      </section>
    );
  }

  if (prefersReducedMotion) {
    return (
      <section aria-label="Constellation with reduced motion">
        <p style={{ color: "#bcb", lineHeight: 1.6 }}>
          Motion is reduced. Browse the constellation as a participant list
          instead of an animated simulation.
        </p>
        <SubjectNavigation nodes={nodes} />
      </section>
    );
  }

  return (
    <section>
      <div
        style={{ width: "100%", height: "70vh", minHeight: 480 }}
        aria-label={`Animated constellation of ${nodes.length} anonymous participants`}
        role="img"
      >
        <ForceGraph2D
          graphData={{ nodes, links }}
          backgroundColor="#0a0a0a"
          cooldownTicks={120}
          nodeRelSize={3}
          linkColor={(link: GraphLink) =>
            `rgba(255,255,255,${Math.max(0.05, link.similarity - 0.7) * 2})`
          }
          linkWidth={(link: GraphLink) => Math.max(0.3, link.similarity - 0.5)}
          nodeLabel={(node: GraphNode) =>
            `${node.cohort}/${node.subjectId} · ${node.dominant ?? "—"} · ${(node.confidence * 100).toFixed(1)}%`
          }
          nodeCanvasObject={(
            node: GraphNode,
            ctx: CanvasRenderingContext2D,
            scale: number,
          ) => {
            const radius = Math.max(1.5, 3 / Math.sqrt(scale));
            ctx.beginPath();
            ctx.arc(node.x ?? 0, node.y ?? 0, radius, 0, 2 * Math.PI);
            ctx.fillStyle = node.color;
            ctx.fill();
            if (scale > 6) {
              ctx.font = `${Math.max(2, 8 / Math.sqrt(scale))}px Georgia, serif`;
              ctx.fillStyle = "#cfcfcf";
              ctx.textAlign = "center";
              ctx.fillText(node.id, node.x ?? 0, (node.y ?? 0) + radius + 4);
            }
          }}
          onNodeClick={(node: GraphNode) => {
            if (!isBrowser || !node?.id) return;
            window.location.href = `/${node.cohort}/${node.subjectId}`;
          }}
        />
      </div>
      <SubjectNavigation nodes={nodes} />
    </section>
  );
}
