"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import type { ComponentType, MutableRefObject } from "react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

type GraphNode = {
  id: string;
  subjectId: string;
  cohort: string;
  dominant: string | null;
  confidence: number;
  color: string;
  emotionColor: string;
  fx: number;
  fy: number;
  x?: number;
  y?: number;
};

type GraphLink = {
  source: string | GraphNode;
  target: string | GraphNode;
  similarity: number;
  edgeId: string;
};

export type ConstellationCorpus = {
  subjects: Array<{
    corpusId: string;
    subjectId: string;
    cohort: string;
    dominant: string | null;
    confidence: number;
  }>;
  edges: Array<{
    source: string;
    target: string;
    similarity: number;
    edgeId: string;
  }>;
};

type GraphApi = {
  zoom: {
    (): number;
    (scale: number, durationMs?: number): unknown;
  };
  zoomToFit: (
    durationMs?: number,
    padding?: number,
    nodeFilter?: (node: GraphNode) => boolean,
  ) => unknown;
};

const COHORTS = ["counters", "imaginers", "listeners", "lonely"] as const;

const COHORT_LABELS: Record<string, string> = {
  counters: "Counters",
  imaginers: "Imaginers",
  listeners: "Listeners",
  lonely: "Lonely",
};

const COHORT_COLORS: Record<string, string> = {
  counters: "#93adff",
  imaginers: "#ffbc91",
  listeners: "#b9a3ff",
  lonely: "#8de4d2",
};

const EMOTION_COLORS: Record<string, string> = {
  amusement: "#ffcf70",
  inspiration: "#c8ff8c",
  joy: "#ffe39b",
  tenderness: "#f2a7c4",
  anger: "#ff796f",
  fear: "#a79aff",
  disgust: "#8dbc7a",
  sadness: "#7ea4d8",
  neutral: "#c5c1b9",
};

const CLUSTER_CENTERS: Record<string, { x: number; y: number }> = {
  counters: { x: -165, y: -115 },
  imaginers: { x: 155, y: -90 },
  listeners: { x: -145, y: 125 },
  lonely: { x: 155, y: 120 },
};

const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), {
  ssr: false,
  loading: () => (
    <div className="graph-loading" role="status">
      <span />
      Preparing the field…
    </div>
  ),
}) as unknown as ComponentType<Record<string, unknown>>;

function endpointId(endpoint: string | GraphNode): string {
  return typeof endpoint === "string" ? endpoint : endpoint.id;
}

function SubjectNavigation({ nodes }: { nodes: GraphNode[] }) {
  return (
    <details className="subject-navigator">
      <summary>Browse all {nodes.length} participants by keyboard</summary>
      <ul>
        {nodes.map((node) => (
          <li key={node.id}>
            <Link href={`/${node.cohort}/${node.subjectId}`}>
              {node.cohort}/{node.subjectId}
            </Link>
          </li>
        ))}
      </ul>
    </details>
  );
}

function useElementSize() {
  const [element, setElement] = useState<HTMLElement | null>(null);
  const [size, setSize] = useState({ width: 0, height: 0 });
  const ref = useCallback((node: HTMLElement | null) => {
    setElement(node);
  }, []);

  useEffect(() => {
    if (!element) return;

    const update = () => {
      const rect = element.getBoundingClientRect();
      setSize({
        width: Math.max(1, Math.floor(rect.width)),
        height: Math.max(1, Math.floor(rect.height)),
      });
    };
    update();

    const observer = new ResizeObserver(update);
    observer.observe(element);
    return () => observer.disconnect();
  }, [element]);

  return { ref, ...size };
}

export default function Constellation({
  corpus,
}: {
  corpus: ConstellationCorpus;
}) {
  const graphRef = useRef<GraphApi | null>(null);
  const [prefersReducedMotion, setPrefersReducedMotion] = useState<
    boolean | null
  >(null);
  const [activeCohort, setActiveCohort] = useState("all");
  const [colorMode, setColorMode] = useState<"cohort" | "emotion">("cohort");
  const [uncertainOnly, setUncertainOnly] = useState(false);
  const [hovered, setHovered] = useState<GraphNode | null>(null);
  const { ref: frameRef, width, height } = useElementSize();

  const nodes = useMemo<GraphNode[]>(() => {
    const cohortIndexes = new Map<string, number>();
    return corpus.subjects.map((subject) => {
      const index = cohortIndexes.get(subject.cohort) ?? 0;
      cohortIndexes.set(subject.cohort, index + 1);
      const center = CLUSTER_CENTERS[subject.cohort] ?? { x: 0, y: 0 };
      const angle = index * 2.399963229728653;
      const radius = 18 + Math.sqrt(index + 1) * 11.5;
      const confidence = subject.confidence;
      return {
        id: subject.corpusId,
        subjectId: subject.subjectId,
        cohort: subject.cohort,
        dominant: subject.dominant,
        confidence,
        color: COHORT_COLORS[subject.cohort] ?? "#c5c1b9",
        emotionColor:
          EMOTION_COLORS[subject.dominant ?? "neutral"] ??
          "#c5c1b9",
        fx: center.x + Math.cos(angle) * radius,
        fy: center.y + Math.sin(angle) * radius * 0.78,
      };
    });
  }, [corpus.subjects]);

  const visibleNodes = useMemo(
    () =>
      nodes.filter(
        (node) =>
          (activeCohort === "all" || node.cohort === activeCohort) &&
          (!uncertainOnly || node.confidence < 0.35),
      ),
    [activeCohort, nodes, uncertainOnly],
  );

  const visibleIds = useMemo(
    () => new Set(visibleNodes.map((node) => node.id)),
    [visibleNodes],
  );

  const visibleLinks = useMemo<GraphLink[]>(
    () =>
      corpus.edges
        .filter(
          (edge) =>
            visibleIds.has(edge.source) && visibleIds.has(edge.target),
        )
        .map((edge) => ({
          source: edge.source,
          target: edge.target,
          similarity: edge.similarity,
          edgeId: edge.edgeId,
        })),
    [corpus.edges, visibleIds],
  );

  const fitGraph = useCallback(() => {
    graphRef.current?.zoomToFit(650, width < 700 ? 76 : 110);
  }, [width]);

  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const updatePreference = () => setPrefersReducedMotion(query.matches);
    updatePreference();
    query.addEventListener("change", updatePreference);
    return () => query.removeEventListener("change", updatePreference);
  }, []);

  useEffect(() => {
    if (!width || !height || prefersReducedMotion !== false) return;
    const timer = window.setTimeout(fitGraph, 160);
    return () => window.clearTimeout(timer);
  }, [
    activeCohort,
    fitGraph,
    height,
    prefersReducedMotion,
    uncertainOnly,
    width,
  ]);

  const connectedToHovered = useCallback(
    (link: GraphLink) =>
      hovered !== null &&
      (endpointId(link.source) === hovered.id ||
        endpointId(link.target) === hovered.id),
    [hovered],
  );

  if (prefersReducedMotion === null) {
    return (
      <section className="reduced-field" aria-label="Constellation loading">
        Reading your motion preference…
      </section>
    );
  }

  if (prefersReducedMotion) {
    return (
      <section
        className="reduced-field"
        aria-label="Constellation with reduced motion"
      >
        <p className="eyebrow">The field / still mode</p>
        <h3>Motion is reduced.</h3>
        <p className="lede">
          The animated canvas has become a quiet index. Every participant and
          every letter remains reachable.
        </p>
        <SubjectNavigation nodes={nodes} />
      </section>
    );
  }

  return (
    <>
      <section
        className="graph-frame"
        ref={frameRef}
        aria-label={`Interactive constellation of ${nodes.length} anonymous participants`}
      >
        <div
          className="graph-canvas"
          role="img"
          aria-label={`Constellation showing ${visibleNodes.length} anonymous participants and ${visibleLinks.length} model-inferred affinities`}
        >
          {width > 0 && height > 0 && (
            <ForceGraph2D
              ref={graphRef as MutableRefObject<GraphApi | null>}
              width={width}
              height={height}
              graphData={{ nodes: visibleNodes, links: visibleLinks }}
              backgroundColor="rgba(0,0,0,0)"
              cooldownTicks={1}
              enableNodeDrag={false}
              minZoom={0.45}
              maxZoom={12}
              nodeRelSize={4}
              linkColor={(link: GraphLink) =>
                connectedToHovered(link)
                  ? "rgba(200,255,140,0.72)"
                  : `rgba(226,224,215,${0.055 + (link.similarity - 0.85) * 0.45})`
              }
              linkWidth={(link: GraphLink) =>
                connectedToHovered(link) ? 1.2 : 0.32
              }
              nodeLabel={(node: GraphNode) =>
                `${COHORT_LABELS[node.cohort] ?? node.cohort} / ${node.subjectId} · ${node.dominant ?? "unread"} · ${(node.confidence * 100).toFixed(1)}% confidence`
              }
              nodeCanvasObject={(
                node: GraphNode,
                ctx: CanvasRenderingContext2D,
                scale: number,
              ) => {
                const x = node.x ?? node.fx;
                const y = node.y ?? node.fy;
                const isHovered = hovered?.id === node.id;
                const color =
                  colorMode === "emotion" ? node.emotionColor : node.color;
                const radius = isHovered ? 5.6 : 2.25;

                if (isHovered) {
                  ctx.beginPath();
                  ctx.arc(x, y, 12, 0, Math.PI * 2);
                  ctx.fillStyle = `${color}1f`;
                  ctx.fill();
                  ctx.beginPath();
                  ctx.arc(x, y, 7.5, 0, Math.PI * 2);
                  ctx.strokeStyle = color;
                  ctx.lineWidth = 0.8;
                  ctx.stroke();
                }

                ctx.beginPath();
                ctx.arc(x, y, radius, 0, Math.PI * 2);
                ctx.fillStyle = color;
                ctx.fill();

                ctx.beginPath();
                ctx.arc(x - radius * 0.24, y - radius * 0.3, radius * 0.28, 0, Math.PI * 2);
                ctx.fillStyle = "rgba(255,255,255,0.85)";
                ctx.fill();

                if (isHovered && scale > 0.7) {
                  ctx.font = `${Math.max(8, 12 / scale)}px "IBM Plex Mono", monospace`;
                  ctx.fillStyle = "#f1eadc";
                  ctx.textAlign = "center";
                  ctx.fillText(node.subjectId, x, y + 18 / scale);
                }
              }}
              nodePointerAreaPaint={(
                node: GraphNode,
                paintColor: string,
                ctx: CanvasRenderingContext2D,
              ) => {
                ctx.beginPath();
                ctx.arc(node.x ?? node.fx, node.y ?? node.fy, 8, 0, Math.PI * 2);
                ctx.fillStyle = paintColor;
                ctx.fill();
              }}
              onNodeHover={(node: GraphNode | null) => setHovered(node)}
              onNodeClick={(node: GraphNode) => {
                window.location.href = `/${node.cohort}/${node.subjectId}`;
              }}
              onBackgroundClick={() => setHovered(null)}
              onEngineStop={fitGraph}
              onRenderFramePost={(
                ctx: CanvasRenderingContext2D,
                scale: number,
              ) => {
                if (activeCohort !== "all" || scale < 0.65) return;
                ctx.save();
                ctx.textAlign = "center";
                ctx.font = `${Math.max(7, 10 / scale)}px "IBM Plex Mono", monospace`;
                for (const cohort of COHORTS) {
                  const center = CLUSTER_CENTERS[cohort];
                  ctx.fillStyle = `${COHORT_COLORS[cohort]}b8`;
                  ctx.fillText(
                    `THE ${COHORT_LABELS[cohort].toUpperCase()}`,
                    center.x,
                    center.y - 82,
                  );
                }
                ctx.restore();
              }}
            />
          )}
        </div>

        <div className="graph-topbar">
          <span className="graph-kicker">Live corpus / drag to move</span>
          <div className="graph-controls" aria-label="Graph view controls">
            <button
              className="graph-button"
              type="button"
              title="Zoom out"
              aria-label="Zoom out"
              onClick={() => {
                const zoom = graphRef.current?.zoom() ?? 1;
                graphRef.current?.zoom(Math.max(0.45, zoom / 1.35), 240);
              }}
            >
              −
            </button>
            <button
              className="graph-button"
              type="button"
              title="Fit constellation"
              aria-label="Fit constellation"
              onClick={fitGraph}
            >
              ○
            </button>
            <button
              className="graph-button"
              type="button"
              title="Zoom in"
              aria-label="Zoom in"
              onClick={() => {
                const zoom = graphRef.current?.zoom() ?? 1;
                graphRef.current?.zoom(Math.min(12, zoom * 1.35), 240);
              }}
            >
              +
            </button>
          </div>
        </div>

        <div className={`graph-focus ${hovered ? "" : "graph-focus--idle"}`}>
          <span className="graph-focus__label">
            {hovered ? "Light under observation" : "How to enter"}
          </span>
          <span className="graph-focus__name">
            {hovered
              ? `${COHORT_LABELS[hovered.cohort]} / ${hovered.subjectId}`
              : "Hover a light to meet a stranger."}
          </span>
          {hovered && (
            <span className="graph-focus__meta">
              {hovered.dominant ?? "unread"} ·{" "}
              {(hovered.confidence * 100).toFixed(1)}% model confidence · click
              to open
            </span>
          )}
        </div>

        <div className="graph-bottombar">
          <div className="graph-filters" aria-label="Filter the constellation">
            <button
              className="pill"
              type="button"
              aria-pressed={activeCohort === "all"}
              onClick={() => setActiveCohort("all")}
            >
              All
            </button>
            {COHORTS.map((cohort) => (
              <button
                className="pill"
                style={
                  {
                    "--pill-color": COHORT_COLORS[cohort],
                  } as React.CSSProperties
                }
                type="button"
                aria-pressed={activeCohort === cohort}
                onClick={() => setActiveCohort(cohort)}
                key={cohort}
              >
                <span className="pill__dot" />
                {COHORT_LABELS[cohort]}
              </button>
            ))}
            <button
              className="pill"
              type="button"
              aria-pressed={colorMode === "emotion"}
              onClick={() =>
                setColorMode((mode) =>
                  mode === "cohort" ? "emotion" : "cohort",
                )
              }
            >
              Color: {colorMode}
            </button>
            <button
              className="pill"
              type="button"
              aria-pressed={uncertainOnly}
              onClick={() => setUncertainOnly((active) => !active)}
            >
              Uncertain
            </button>
          </div>
          <div className="graph-status" aria-live="polite">
            {visibleNodes.length} lights
            <br />
            {visibleLinks.length} affinities
          </div>
        </div>
      </section>
      <div className="page-shell">
        <SubjectNavigation nodes={nodes} />
      </div>
    </>
  );
}
