"use client";

import dynamic from "next/dynamic";
import type { ComponentType } from "react";

import type { Corpus } from "@/lib/corpus";

type GraphNode = {
  id: string;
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

export default function Constellation({ corpus }: ConstellationProps) {
  const data = {
    nodes: corpus.subjects.map((subject) => ({
      id: subject.subject_id,
      cohort: subject.cohort,
      dominant: subject.prediction?.dominant_emotion ?? null,
      confidence: subject.prediction?.mean_confidence ?? 0,
      color: COHORT_COLORS[subject.cohort] ?? "#bbbbbb",
    })),
    links: corpus.edges.map((edge) => ({
      source: edge.source,
      target: edge.target,
      similarity: edge.similarity,
      edgeId: edge.edge_id,
    })),
  };

  const nodesById: Record<string, GraphNode> = {};
  for (const node of data.nodes as GraphNode[]) nodesById[node.id] = node;

  const isBrowser = typeof window !== "undefined";

  return (
    <div
      style={{ width: "100%", height: "70vh", minHeight: 480 }}
      aria-label={`Constellation of ${data.nodes.length} anonymous participants`}
      role="img"
    >
      <ForceGraph2D
        graphData={data}
        backgroundColor="#0a0a0a"
        cooldownTicks={120}
        nodeRelSize={3}
        linkColor={(link: GraphLink) =>
          `rgba(255,255,255,${Math.max(0.05, link.similarity - 0.7) * 2})`
        }
        linkWidth={(link: GraphLink) => Math.max(0.3, link.similarity - 0.5)}
        nodeLabel={(node: GraphNode) =>
          `${node.id} · ${node.dominant ?? "—"} · ${(node.confidence * 100).toFixed(1)}%`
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
          const cohort = node.cohort;
          window.location.href = `/${cohort}/${node.id}`;
        }}
      />
    </div>
  );
}
