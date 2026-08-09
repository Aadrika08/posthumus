"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
  COHORT_LABELS,
  EMOTION_LABELS,
  glyphFor,
  isOn,
  levelFor,
  matrixFor,
  traceGlyph,
} from "@/lib/dither";

export interface FieldNode {
  corpusId: string;
  subjectId: string;
  cohort: string;
  emotion: string;
  confidence: number;
}

export interface FieldEdge {
  source: string;
  target: string;
  similarity: number;
}

interface Placed extends FieldNode {
  x: number;
  y: number;
}

const UNCERTAIN_BELOW = 0.35;
const GOLDEN_ANGLE = 2.399963229728653;
const TILE = 4; // cells per side of a participant's mark
const HIT_RADIUS = 16; // px
const PRINT_MS = 1100;

// Four clusters on the points of a diamond. Radius scales with the square
// root of the population, so 109 and 21 read as proportionate rather than
// as one blot swallowing a speck.
// A big cohort opposite a small one on each axis, so the silhouette fills a
// square frame instead of stretching along whichever axis holds both crowds.
const ARMS: Record<string, { dx: number; dy: number }> = {
  imaginers: { dx: 0, dy: -1 },
  counters: { dx: 0, dy: 1 },
  lonely: { dx: 1, dy: 0 },
  listeners: { dx: -1, dy: 0 },
};
// Wide enough that a participant stays a separate mark rather than melting
// into the cluster: black space between people is most of the composition.
const ARM_LENGTH = 210;
const SPREAD = 17;

function place(nodes: FieldNode[]): Placed[] {
  const seen = new Map<string, number>();
  return nodes.map((node) => {
    const index = seen.get(node.cohort) ?? 0;
    seen.set(node.cohort, index + 1);
    const arm = ARMS[node.cohort] ?? { dx: 0, dy: 0 };
    const angle = index * GOLDEN_ANGLE;
    const radius = SPREAD * Math.sqrt(index + 1);
    return {
      ...node,
      x: arm.dx * ARM_LENGTH + Math.cos(angle) * radius,
      y: arm.dy * ARM_LENGTH + Math.sin(angle) * radius,
    };
  });
}

export default function Field({
  nodes,
  edges,
}: {
  nodes: FieldNode[];
  edges: FieldEdge[];
}) {
  const router = useRouter();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const wrapRef = useRef<HTMLDivElement | null>(null);

  const [reduced, setReduced] = useState<boolean | null>(null);
  const [cohort, setCohort] = useState<string>("all");
  const [uncertainOnly, setUncertainOnly] = useState(false);
  const [hovered, setHovered] = useState<Placed | null>(null);

  const placed = useMemo(() => place(nodes), [nodes]);

  const visible = useMemo(() => {
    return placed.filter(
      (node) =>
        (cohort === "all" || node.cohort === cohort) &&
        (!uncertainOnly || node.confidence < UNCERTAIN_BELOW),
    );
  }, [placed, cohort, uncertainOnly]);

  const visibleEdges = useMemo(() => {
    const index = new Map(visible.map((node) => [node.corpusId, node]));
    return edges
      .map((edge) => {
        const a = index.get(edge.source);
        const b = index.get(edge.target);
        return a && b ? { a, b, similarity: edge.similarity } : null;
      })
      .filter((edge): edge is { a: Placed; b: Placed; similarity: number } => edge !== null);
  }, [edges, visible]);

  // View transform, kept in a ref so panning never re-renders React.
  const view = useRef({ zoom: 1, panX: 0, panY: 0 });
  const printedAt = useRef(0);
  const frame = useRef(0);
  const drawRef = useRef<() => void>(() => {});

  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReduced(query.matches);
    const listen = () => setReduced(query.matches);
    query.addEventListener("change", listen);
    return () => query.removeEventListener("change", listen);
  }, []);

  const fit = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas || visible.length === 0) return;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    let minX = Infinity;
    let maxX = -Infinity;
    let minY = Infinity;
    let maxY = -Infinity;
    for (const node of visible) {
      if (node.x < minX) minX = node.x;
      if (node.x > maxX) maxX = node.x;
      if (node.y < minY) minY = node.y;
      if (node.y > maxY) maxY = node.y;
    }
    // Asymmetric: the overlaid bars own the top and bottom of the frame, so
    // the composition is fitted to the clear space between them.
    const padX = 56;
    const padTop = 88;
    const padBottom = 132;
    const zoom = Math.min(
      (width - padX * 2) / Math.max(maxX - minX, 1),
      (height - padTop - padBottom) / Math.max(maxY - minY, 1),
    );
    view.current = {
      zoom: Math.min(Math.max(zoom, 0.3), 8),
      panX: (minX + maxX) / 2,
      // Raise the centre by half the padding difference, clearing the taller
      // bottom bar rather than sliding underneath it.
      panY: (minY + maxY) / 2 + (padBottom - padTop) / 2 / Math.max(zoom, 0.3),
    };
  }, [visible]);

  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (canvas.width !== Math.round(width * dpr)) {
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
    }

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, height);

    const { zoom, panX, panY } = view.current;
    const cx = width / 2;
    const cy = height / 2;
    const toScreenX = (x: number) => (x - panX) * zoom + cx;
    const toScreenY = (y: number) => (y - panY) * zoom + cy;

    // The lattice cell, in whole pixels so every mark stays crisp.
    const cell = Math.min(10, Math.max(3, Math.round(zoom * 2.4)));
    const snap = (n: number) => Math.round(n / cell) * cell;

    // The page prints: the head passes down the frame once, then stops.
    const elapsed = printedAt.current === 0 ? PRINT_MS : performance.now() - printedAt.current;
    const printing = elapsed < PRINT_MS;
    if (printing) {
      ctx.save();
      ctx.beginPath();
      ctx.rect(0, 0, width, (elapsed / PRINT_MS) * height);
      ctx.clip();
    }

    ctx.lineCap = "square";

    // Affinities, as runs of dots quantised onto the same lattice. Tighter
    // spacing means a closer cosine; nothing here is a relationship.
    ctx.strokeStyle = "rgba(232, 230, 224, 0.22)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (const { a, b, similarity } of visibleEdges) {
      const x1 = toScreenX(a.x);
      const y1 = toScreenY(a.y);
      const x2 = toScreenX(b.x);
      const y2 = toScreenY(b.y);
      const span = Math.hypot(x2 - x1, y2 - y1);
      // Sparse enough to stay a run of dots, and capped: 910 edges drawn at
      // full length turn the field into a grey wash and the people vanish
      // inside it. A closer cosine buys a few more dots, nothing more.
      const gap = cell * (9 - Math.min(4.5, (similarity - 0.85) * 30));
      const steps = Math.min(22, Math.floor(span / gap));
      for (let i = 1; i < steps; i += 1) {
        const t = i / steps;
        const px = snap(x1 + (x2 - x1) * t);
        const py = snap(y1 + (y2 - y1) * t);
        ctx.moveTo(px, py);
        ctx.lineTo(px + 0.02, py);
      }
    }
    ctx.stroke();

    // Participants. Density is confidence, texture is cohort, glyph is the
    // emotion the classifier reached for.
    const arm = Math.max(1, cell * 0.3);
    ctx.strokeStyle = "rgba(232, 230, 224, 0.92)";
    ctx.lineWidth = Math.max(1, Math.round(cell / 5));
    ctx.beginPath();
    for (const node of visible) {
      if (node === hovered) continue;
      traceNode(ctx, node, toScreenX(node.x), toScreenY(node.y), cell, arm);
    }
    ctx.stroke();

    if (hovered && visible.includes(hovered)) {
      const hx = toScreenX(hovered.x);
      const hy = toScreenY(hovered.y);
      ctx.strokeStyle = "#e8e6e0";
      ctx.lineWidth = Math.max(1, Math.round(cell / 4));
      ctx.beginPath();
      traceNode(ctx, hovered, hx, hy, cell, arm);
      ctx.stroke();

      const box = cell * TILE;
      ctx.strokeStyle = "rgba(232, 230, 224, 0.55)";
      ctx.lineWidth = 1;
      ctx.strokeRect(
        Math.round(hx - box) + 0.5,
        Math.round(hy - box) + 0.5,
        box * 2,
        box * 2,
      );
    }

    if (printing) ctx.restore();

    // The head passes once. After that the field is a still page.
    frame.current = printing ? requestAnimationFrame(() => drawRef.current()) : 0;
  }, [visible, visibleEdges, hovered]);

  drawRef.current = draw;

  // The page prints once, on arrival. Filtering refits the view but never
  // reruns the head — a printer does not reprint because you squinted.
  useEffect(() => {
    if (reduced !== false) return;
    printedAt.current = performance.now();
    frame.current = requestAnimationFrame(() => drawRef.current());
    return () => cancelAnimationFrame(frame.current);
  }, [reduced]);

  useEffect(() => {
    if (reduced !== false) return;
    fit();
    drawRef.current();
  }, [reduced, fit]);

  useEffect(() => {
    if (reduced !== false) return;
    drawRef.current();
  }, [reduced, draw]);

  useEffect(() => {
    if (reduced !== false) return;
    const wrap = wrapRef.current;
    if (!wrap) return;
    const observer = new ResizeObserver(() => {
      fit();
      drawRef.current();
    });
    observer.observe(wrap);
    return () => observer.disconnect();
  }, [reduced, fit]);

  const pick = useCallback(
    (clientX: number, clientY: number): Placed | null => {
      const canvas = canvasRef.current;
      if (!canvas) return null;
      const rect = canvas.getBoundingClientRect();
      const { zoom, panX, panY } = view.current;
      const px = clientX - rect.left;
      const py = clientY - rect.top;
      let best: Placed | null = null;
      let bestDistance = HIT_RADIUS;
      for (const node of visible) {
        const dx = (node.x - panX) * zoom + rect.width / 2 - px;
        const dy = (node.y - panY) * zoom + rect.height / 2 - py;
        const distance = Math.hypot(dx, dy);
        if (distance < bestDistance) {
          bestDistance = distance;
          best = node;
        }
      }
      return best;
    },
    [visible],
  );

  const dragging = useRef<{ x: number; y: number; moved: boolean } | null>(null);

  const onPointerDown = (event: React.PointerEvent<HTMLCanvasElement>) => {
    event.currentTarget.setPointerCapture(event.pointerId);
    dragging.current = { x: event.clientX, y: event.clientY, moved: false };
  };

  const onPointerMove = (event: React.PointerEvent<HTMLCanvasElement>) => {
    const drag = dragging.current;
    if (drag) {
      const dx = event.clientX - drag.x;
      const dy = event.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) drag.moved = true;
      drag.x = event.clientX;
      drag.y = event.clientY;
      view.current.panX -= dx / view.current.zoom;
      view.current.panY -= dy / view.current.zoom;
      drawRef.current();
      return;
    }
    const found = pick(event.clientX, event.clientY);
    if (found !== hovered) setHovered(found);
  };

  const onPointerUp = (event: React.PointerEvent<HTMLCanvasElement>) => {
    const drag = dragging.current;
    dragging.current = null;
    if (drag && !drag.moved) {
      const found = pick(event.clientX, event.clientY);
      if (found) router.push(`/${found.cohort}/${found.subjectId}`);
    }
  };

  const onWheel = (event: React.WheelEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const { zoom, panX, panY } = view.current;
    const next = Math.min(8, Math.max(0.3, zoom * (event.deltaY < 0 ? 1.12 : 0.89)));
    // Keep the point under the cursor fixed while the scale changes.
    const ox = event.clientX - rect.left - rect.width / 2;
    const oy = event.clientY - rect.top - rect.height / 2;
    view.current = {
      zoom: next,
      panX: panX + ox / zoom - ox / next,
      panY: panY + oy / zoom - oy / next,
    };
    drawRef.current();
  };

  const nudgeZoom = (factor: number) => {
    view.current.zoom = Math.min(8, Math.max(0.3, view.current.zoom * factor));
    drawRef.current();
  };

  const counts = useMemo(() => {
    const byCohort = new Map<string, number>();
    for (const node of placed) {
      byCohort.set(node.cohort, (byCohort.get(node.cohort) ?? 0) + 1);
    }
    return byCohort;
  }, [placed]);

  if (reduced === null) {
    return (
      <div className="field">
        <p className="field__loading">Reading your motion preference…</p>
      </div>
    );
  }

  const label = `A field of ${visible.length} participants drawn as dot density, joined by ${visibleEdges.length} affinities the model inferred.`;

  return (
    <>
      {reduced ? (
        <div className="field">
          <p className="field__loading field__still">
            Motion is reduced. The field does not print. Browse all{" "}
            {placed.length} participants by keyboard below.
          </p>
        </div>
      ) : (
        <div className="field" ref={wrapRef}>
          <canvas
            aria-label={label}
            className="field__canvas"
            onPointerDown={onPointerDown}
            onPointerLeave={() => setHovered(null)}
            onPointerMove={onPointerMove}
            onPointerUp={onPointerUp}
            onWheel={onWheel}
            ref={canvasRef}
            role="img"
          />
          <div className="field__bar field__bar--top">
            <span className="field__count">
              Density is confidence · glyph is predicted emotion
            </span>
            <span className="toggles">
              <button className="toggle" onClick={() => nudgeZoom(0.8)} type="button">
                Zoom out
              </button>
              <button
                className="toggle"
                onClick={() => {
                  fit();
                  drawRef.current();
                }}
                type="button"
              >
                Fit
              </button>
              <button className="toggle" onClick={() => nudgeZoom(1.25)} type="button">
                Zoom in
              </button>
            </span>
          </div>
          <div className="field__bar field__bar--bottom">
            <span className="toggles">
              <button
                className={`toggle${cohort === "all" ? " toggle--on" : ""}`}
                onClick={() => setCohort("all")}
                type="button"
              >
                All
              </button>
              {Object.keys(ARMS).map((key) => (
                <button
                  className={`toggle${cohort === key ? " toggle--on" : ""}`}
                  key={key}
                  onClick={() => setCohort(key)}
                  type="button"
                >
                  {key}
                </button>
              ))}
              <button
                className={`toggle${uncertainOnly ? " toggle--on" : ""}`}
                onClick={() => setUncertainOnly((on) => !on)}
                type="button"
              >
                Under 0.35
              </button>
            </span>
            <span className="field__count" role="status">
              {visible.length} marks · {visibleEdges.length} affinities
            </span>
          </div>
          {hovered && (
            <p className="field__focus">
              <strong>{hovered.subjectId}</strong>
              {COHORT_LABELS[hovered.cohort] ?? hovered.cohort} ·{" "}
              {EMOTION_LABELS[hovered.emotion] ?? hovered.emotion} ·{" "}
              {hovered.confidence.toFixed(3)} confidence
            </p>
          )}
        </div>
      )}
      <Navigator nodes={placed} counts={counts} />
    </>
  );
}

function traceNode(
  ctx: CanvasRenderingContext2D,
  node: Placed,
  sx: number,
  sy: number,
  cell: number,
  arm: number,
) {
  const matrix = matrixFor(node.cohort);
  const level = levelFor(node.confidence);
  const glyph = glyphFor(node.emotion);
  const origin = -TILE / 2;
  for (let gy = 0; gy < TILE; gy += 1) {
    for (let gx = 0; gx < TILE; gx += 1) {
      if (!isOn(gx, gy, level, matrix)) continue;
      traceGlyph(
        ctx,
        glyph,
        Math.round(sx + (origin + gx) * cell) + cell / 2,
        Math.round(sy + (origin + gy) * cell) + cell / 2,
        arm,
      );
    }
  }
}

function Navigator({
  nodes,
  counts,
}: {
  nodes: FieldNode[];
  counts: Map<string, number>;
}) {
  return (
    <details className="navigator">
      <summary>
        Browse all {nodes.length} participants by keyboard
      </summary>
      {Object.keys(ARMS).map((cohort) => (
        <div className="navigator__group" key={cohort}>
          <p className="tag">
            {COHORT_LABELS[cohort] ?? cohort} · {counts.get(cohort) ?? 0}
          </p>
          <ul className="navigator__list">
            {nodes
              .filter((node) => node.cohort === cohort)
              .map((node) => (
                <li key={node.corpusId}>
                  <Link href={`/${node.cohort}/${node.subjectId}`}>
                    {node.subjectId}
                  </Link>
                </li>
              ))}
          </ul>
        </div>
      ))}
    </details>
  );
}
