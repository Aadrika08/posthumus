"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

import { COHORT_LABELS, EMOTION_LABELS, matrixFor } from "@/lib/dither";
import type { FieldPoint, FieldLink } from "@/lib/layout";
import { TERRAIN_EXTENT, buildTerrain } from "@/lib/terrain";

/** --ink, the only foreground value the whole archive uses. */
const INK = "vec3(0.9098, 0.9020, 0.8784)";

const HIT_RADIUS = 22; // css px
const CAMERA_KEY = "field.camera";

// The band over which the chrome resolves, as a multiple of the opening
// framing distance. The page therefore loads at a zoom of exactly 1, which
// lands around 0.42 — faint but present, so nobody arrives at a page with no
// visible way out — and it lands there on every screen, however far back that
// screen's aspect made the camera start.
const CHROME_NEAR = 0.55;
const CHROME_FAR = 1.55;
/** Below this the panel is too faint to be worth clicking through. */
const CHROME_LIVE = 0.25;

/* ------------------------------------------------------------------ shaders */

const TERRAIN_VERT = `
attribute float aShade;
attribute float aDither;
attribute float aHash;

uniform float uProjScale;   // device px per world unit at unit depth
uniform float uCellSize;    // world width of one lattice cell
uniform float uFogNear;
uniform float uFogFar;
uniform float uHoverOn;
uniform float uHoverR;
uniform vec3  uHoverPos;

varying float vShade;
varying float vDither;

void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  float depth = max(0.001, -mv.z);
  float pxPerWorld = uProjScale / depth;
  float spacing = uCellSize * pxPerWorld;

  // Screen-space density thinning. The dither threshold is baked in world
  // space so it never crawls, but that means several lattice cells can fall
  // inside one pixel at distance. Rather than let them alias into a grey
  // wash, drop marks by a stable per-point hash: the field thins out, it does
  // not flicker.
  float keep = clamp(spacing, 0.05, 1.0);
  if (spacing < 1.0 && aHash > keep) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    return;
  }

  // Fewer marks would read as a darker surface, so brighten what survives to
  // hold the apparent density roughly constant through a zoom.
  float s = aShade / pow(keep, 0.62);
  s *= mix(1.0, 0.42, smoothstep(uFogNear, uFogFar, depth));
  s += uHoverOn * 0.22 * (1.0 - smoothstep(0.0, uHoverR, distance(position, uHoverPos)));

  vShade = s;
  vDither = aDither;
  // The upper bound is what lets the surface still read as continuous on a
  // small screen, where the lattice is coarse and the camera sits further
  // back. Past it the marks stay discrete and simply get bigger, which is the
  // illusion breaking apart on purpose rather than dissolving into grey.
  gl_PointSize = clamp(spacing * 0.85, 1.0, 3.2);
  gl_Position = projectionMatrix * mv;
}
`;

const DITHER_FRAG = `
varying float vShade;
varying float vDither;
void main() {
  // One bit. The mark is either printed or it is not.
  if (vShade < vDither) discard;
  gl_FragColor = vec4(${INK}, 1.0);
}
`;

const MARK_VERT = `
attribute float aShade;
attribute float aDither;
attribute float aProm;
attribute float aHover;

uniform float uProjScale;
uniform float uCellSize;
uniform float uFogNear;
uniform float uFogFar;

varying float vShade;
varying float vDither;

void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  float depth = max(0.001, -mv.z);
  float pxPerWorld = uProjScale / depth;
  float spacing = uCellSize * pxPerWorld;

  // At rest a participant is barely more than the ground around them: a
  // little denser, a little larger. Finding one is meant to take looking.
  float s = aShade;
  s *= mix(1.0, 0.42, smoothstep(uFogNear, uFogFar, depth));
  vShade = s + aHover * 2.0;
  vDither = aDither;

  // Tightly capped. Scaled by spacing alone a mark near the camera becomes a
  // fat white square floating over the field, which is exactly the "card
  // hovering above the terrain" this is not supposed to be.
  gl_PointSize = clamp(spacing * (0.9 + 0.7 * aProm), 1.0, 4.0) + aHover * 4.5;
  gl_Position = projectionMatrix * mv;
}
`;

const LINK_VERT = `
attribute float aArc;

uniform vec3  uTarget;
uniform float uNear;
uniform float uEdgeR;

varying float vGate;
varying float vArc;

void main() {
  // Level of detail: affinities only surface near whatever the camera is
  // looking at, and only once it has come close. All 910 at once is a
  // spaghetti graph, not a field.
  vGate = uNear * (1.0 - smoothstep(uEdgeR * 0.55, uEdgeR, distance(position, uTarget)));
  vArc = aArc;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

const LINK_FRAG = `
varying float vGate;
varying float vArc;
uniform float uDash;
void main() {
  if (vGate < 0.04) discard;
  // Dashes measured in world units, so the run of dots belongs to the line
  // rather than sliding along it as the camera moves.
  if (fract(vArc * uDash) > 0.06 + 0.3 * vGate) discard;
  gl_FragColor = vec4(${INK} * 0.62, 1.0);
}
`;

/* -------------------------------------------------------------------- view */

interface Hover {
  index: number;
  x: number;
  y: number;
}

export default function Terrain({
  points,
  links,
}: {
  points: FieldPoint[];
  links: FieldLink[];
}) {
  const router = useRouter();
  const hostRef = useRef<HTMLDivElement | null>(null);
  const [hover, setHover] = useState<Hover | null>(null);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);

  // The hovered index has to reach the GPU without re-running the scene
  // effect, so React state and the render loop each keep their own copy.
  const hoverIndex = useRef(-1);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    /* --------------------------------------------------------------- context */

    // Machines with acceleration switched off, blocklisted drivers, and
    // browsers in a hardened sandbox all fail here. The archive is 265 people
    // and their letters; it does not get to disappear because a GPU context
    // did. Ask for the context before building anything so a refusal costs
    // nothing, and hand over to the index if it comes back empty.
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({
        antialias: false,
        alpha: false,
        powerPreference: "high-performance",
      });
    } catch {
      document.documentElement.dataset.fieldFallback = "yes";
      setFailed(true);
      return () => {
        delete document.documentElement.dataset.fieldFallback;
      };
    }

    /* ---------------------------------------------------------- resolution */

    // Roughly a mark for every seven screen pixels. The surface has to be
    // dense enough to read as continuous from across the room and only break
    // into discrete marks when you come close; at half this it is visibly a
    // scatter of dots at every distance.
    const area = host.clientWidth * host.clientHeight;
    let grid = Math.round(
      Math.sqrt(Math.min(200000, Math.max(40000, area / 7))),
    );
    // ponytail: one static budget from core count, no runtime re-adaptation.
    // The screen-space thinning above already caps how many marks are drawn,
    // so a weak machine mostly pays for generation, once.
    if ((navigator.hardwareConcurrency ?? 4) <= 4) grid = Math.round(grid * 0.72);

    const field = buildTerrain(points, grid);
    const sampler = field.sampler;

    /* --------------------------------------------------------------- scene */

    const scene = new THREE.Scene();
    renderer.setClearColor(0x000000, 1);
    // Capping the ratio makes each mark physically chunkier, which is the
    // photocopied look, and costs a great deal less than a retina buffer.
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.setSize(host.clientWidth, host.clientHeight);
    renderer.domElement.className = "field__canvas";
    renderer.domElement.setAttribute("role", "img");
    renderer.domElement.setAttribute(
      "aria-label",
      `A landscape of ${points.length} participants. Elevation is the model's confidence; position is the affinity it inferred. Every participant is also listed as a link below.`,
    );
    host.appendChild(renderer.domElement);

    // A long lens. Wide angle spreads the ground plane across the frame in
    // hard perspective, which is the single thing that makes a heightfield
    // look like a 3D demo; at 22 degrees the mass reads nearly orthographic,
    // the way a plotted elevation does. A portrait screen has so little
    // horizontal field of view at that focal length that the only way to fit
    // the mass is to retreat until it is a speck, so the lens widens instead.
    const fovFor = (aspect: number) =>
      aspect >= 1.3 ? 22 : 22 + (1.3 - Math.max(0.4, aspect)) * 18;

    const camera = new THREE.PerspectiveCamera(
      fovFor(host.clientWidth / Math.max(1, host.clientHeight)),
      host.clientWidth / Math.max(1, host.clientHeight),
      1,
      4000,
    );

    /* ------------------------------------------------------------- terrain */

    const terrainGeometry = new THREE.BufferGeometry();
    terrainGeometry.setAttribute(
      "position",
      new THREE.BufferAttribute(field.positions, 3),
    );
    terrainGeometry.setAttribute("aShade", new THREE.BufferAttribute(field.shade, 1));
    terrainGeometry.setAttribute("aDither", new THREE.BufferAttribute(field.dither, 1));
    terrainGeometry.setAttribute("aHash", new THREE.BufferAttribute(field.hash, 1));

    const shared = {
      uProjScale: { value: 1 },
      uCellSize: { value: field.cellSize },
      uFogNear: { value: 260 },
      uFogFar: { value: 1100 },
    };
    const terrainUniforms = {
      ...shared,
      uHoverOn: { value: 0 },
      uHoverR: { value: 24 },
      uHoverPos: { value: new THREE.Vector3() },
    };

    const terrain = new THREE.Points(
      terrainGeometry,
      new THREE.ShaderMaterial({
        uniforms: terrainUniforms,
        vertexShader: TERRAIN_VERT,
        fragmentShader: DITHER_FRAG,
      }),
    );
    terrain.frustumCulled = false;
    scene.add(terrain);

    /* -------------------------------------------------------- participants */

    const n = points.length;
    const seated = new Float32Array(n * 3);
    const markShade = new Float32Array(n);
    const markDither = new Float32Array(n);
    const markProm = new Float32Array(n);
    const markHover = new Float32Array(n);

    points.forEach((p, i) => {
      // A participant belongs to the terrain: they sit on the surface their
      // own confidence helped raise, lifted by a hair so the mark is not
      // z-fighting the ground it stands on.
      const y = sampler.heightAt(p.x, p.z) + 0.45;
      seated[i * 3] = p.x;
      seated[i * 3 + 1] = y;
      seated[i * 3 + 2] = p.z;
      markShade[i] = 0.5 + 0.45 * p.prominence;
      const matrix = matrixFor(p.cohort);
      const ix = Math.round((p.x + TERRAIN_EXTENT) / field.cellSize);
      const iz = Math.round((p.z + TERRAIN_EXTENT) / field.cellSize);
      markDither[i] = matrix[iz & 3][ix & 3] / 16;
      markProm[i] = p.prominence;
    });

    const markGeometry = new THREE.BufferGeometry();
    markGeometry.setAttribute("position", new THREE.BufferAttribute(seated, 3));
    markGeometry.setAttribute("aShade", new THREE.BufferAttribute(markShade, 1));
    markGeometry.setAttribute("aDither", new THREE.BufferAttribute(markDither, 1));
    markGeometry.setAttribute("aProm", new THREE.BufferAttribute(markProm, 1));
    const hoverAttribute = new THREE.BufferAttribute(markHover, 1);
    markGeometry.setAttribute("aHover", hoverAttribute);

    const marks = new THREE.Points(
      markGeometry,
      new THREE.ShaderMaterial({
        uniforms: shared,
        vertexShader: MARK_VERT,
        fragmentShader: DITHER_FRAG,
      }),
    );
    marks.frustumCulled = false;
    scene.add(marks);

    /* ------------------------------------------------------------ affinity */

    const linkPositions = new Float32Array(links.length * 6);
    const linkArc = new Float32Array(links.length * 2);
    links.forEach((link, i) => {
      const a = link.a * 3;
      const b = link.b * 3;
      for (let k = 0; k < 3; k += 1) {
        linkPositions[i * 6 + k] = seated[a + k];
        linkPositions[i * 6 + 3 + k] = seated[b + k];
      }
      linkArc[i * 2] = 0;
      linkArc[i * 2 + 1] = Math.hypot(
        seated[a] - seated[b],
        seated[a + 1] - seated[b + 1],
        seated[a + 2] - seated[b + 2],
      );
    });

    const linkUniforms = {
      uTarget: { value: new THREE.Vector3() },
      uNear: { value: 0 },
      uEdgeR: { value: 62 },
      uDash: { value: 0.32 },
    };
    const linkGeometry = new THREE.BufferGeometry();
    linkGeometry.setAttribute("position", new THREE.BufferAttribute(linkPositions, 3));
    linkGeometry.setAttribute("aArc", new THREE.BufferAttribute(linkArc, 1));
    const affinities = new THREE.LineSegments(
      linkGeometry,
      new THREE.ShaderMaterial({
        uniforms: linkUniforms,
        vertexShader: LINK_VERT,
        fragmentShader: LINK_FRAG,
      }),
    );
    affinities.frustumCulled = false;
    scene.add(affinities);

    /* -------------------------------------------------------------- camera */

    // Aim at the centre of mass rather than the origin, so the opening frame
    // is the mountain and not whatever happens to be at 0,0.
    let cx = 0;
    let cz = 0;
    let weight = 0;
    for (let i = 0; i < field.count; i += 1) {
      const h = field.positions[i * 3 + 1];
      const w = h * h;
      cx += field.positions[i * 3] * w;
      cz += field.positions[i * 3 + 2] * w;
      weight += w;
    }
    cx /= Math.max(1e-6, weight);
    cz /= Math.max(1e-6, weight);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = !reduced;
    controls.dampingFactor = 0.075;
    controls.rotateSpeed = 0.45;
    controls.zoomSpeed = 0.75;
    controls.panSpeed = 0.6;
    controls.screenSpacePanning = false;
    controls.minDistance = 45;
    controls.maxDistance = 1150;
    // Never straight down and never below the floor: the landscape is meant
    // to be read against a horizon.
    controls.minPolarAngle = 0.42;
    controls.maxPolarAngle = 1.535;

    // Always build the default framing, even when a stored camera is about to
    // replace it: the chrome measures zoom against *this* distance, so it has
    // to exist whether or not the visitor is returning from a letter.
    {
      controls.target.set(cx, field.maxHeight * 0.34, cz);
      // Barely above the horizontal — about fourteen degrees. Looking down on
      // a heightfield shows the floor receding to a horizon and the mountain
      // becomes a lump on a carpet; from near side-on the floor collapses to
      // a hard line at the base and what is left is a silhouette.
      camera.position.set(
        cx - 232,
        controls.target.y + 103,
        cz + 344,
      );

      // A tall phone has almost no horizontal field of view at this focal
      // length, so the same camera that frames the massif on a laptop lands
      // inside it on a portrait screen. Back off until the mass fits the
      // narrow axis instead of running off both edges.
      const aspect = host.clientWidth / Math.max(1, host.clientHeight);
      const fit = Math.min(1.35, Math.max(1, 1.15 / aspect));
      camera.position.sub(controls.target).multiplyScalar(fit).add(controls.target);
      // A portrait screen has vertical room to spare and none to spare across,
      // so it looks down a little harder: that trades the empty sky for more
      // of the field's depth and brings the mass back to the middle.
      camera.position.y += (fit - 1) * 165;

      // Push the mass off centre and leave the black space the references
      // depend on. Measured in world units, not screen units: the offset and
      // the mountain then shrink together, so the composition holds at any
      // aspect instead of shoving the mass off the edge on a phone.
      const right = new THREE.Vector3()
        .subVectors(controls.target, camera.position)
        .cross(camera.up)
        .normalize();
      controls.target.addScaledVector(right, -4 + (fit - 1) * 40);
    }

    // The chrome resolves relative to the opening framing rather than to
    // absolute world units. A portrait screen opens further back to fit the
    // mass, and measuring in world units would start the panel almost solid
    // there while it is still faint on a laptop.
    const baseDistance = camera.position.distanceTo(controls.target);

    const restored = readCamera();
    if (restored) {
      camera.position.fromArray(restored.p);
      controls.target.fromArray(restored.t);
    }
    controls.update();

    /* --------------------------------------------------------------- sizes */

    function resize() {
      const w = host!.clientWidth;
      const h = host!.clientHeight;
      renderer.setSize(w, h);
      camera.aspect = w / Math.max(1, h);
      camera.fov = fovFor(camera.aspect);
      camera.updateProjectionMatrix();
      // gl_PointSize is in framebuffer pixels, so the scale has to be too.
      shared.uProjScale.value =
        (camera.projectionMatrix.elements[5] * renderer.domElement.height) / 2;
    }
    resize();
    const observer = new ResizeObserver(resize);
    observer.observe(host);

    /* ---------------------------------------------------------- hit testing */

    const scratch = new THREE.Vector3();
    function pick(clientX: number, clientY: number): number {
      const rect = renderer.domElement.getBoundingClientRect();
      const px = clientX - rect.left;
      const py = clientY - rect.top;
      let best = -1;
      let bestD = HIT_RADIUS;
      for (let i = 0; i < n; i += 1) {
        scratch
          .set(seated[i * 3], seated[i * 3 + 1], seated[i * 3 + 2])
          .applyMatrix4(camera.matrixWorldInverse);
        if (scratch.z > -camera.near) continue; // behind the camera
        scratch.applyMatrix4(camera.projectionMatrix);
        const sx = (scratch.x * 0.5 + 0.5) * rect.width;
        const sy = (-scratch.y * 0.5 + 0.5) * rect.height;
        const d = Math.hypot(sx - px, sy - py);
        if (d < bestD) {
          bestD = d;
          best = i;
        }
      }
      // ponytail: no occlusion test. A participant behind a ridge can still
      // be picked. Add a depth read against the framebuffer if that ever
      // reads as a bug rather than as x-ray.
      return best;
    }

    function setHovered(index: number, clientX: number, clientY: number) {
      if (index !== hoverIndex.current) {
        if (hoverIndex.current >= 0) markHover[hoverIndex.current] = 0;
        if (index >= 0) markHover[index] = 1;
        hoverAttribute.needsUpdate = true;
        hoverIndex.current = index;
        terrainUniforms.uHoverOn.value = index >= 0 ? 1 : 0;
        if (index >= 0) {
          terrainUniforms.uHoverPos.value.set(
            seated[index * 3],
            seated[index * 3 + 1],
            seated[index * 3 + 2],
          );
        }
        renderer.domElement.style.cursor = index >= 0 ? "pointer" : "grab";
      }
      setHover(index >= 0 ? { index, x: clientX, y: clientY } : null);
      if (reduced) render();
    }

    /* ------------------------------------------------------------- pointers */

    let down: { x: number; y: number; moved: boolean } | null = null;

    const onPointerDown = (event: PointerEvent) => {
      down = { x: event.clientX, y: event.clientY, moved: false };
    };
    const onPointerMove = (event: PointerEvent) => {
      if (down) {
        if (Math.abs(event.clientX - down.x) + Math.abs(event.clientY - down.y) > 4) {
          down.moved = true;
        }
        return;
      }
      if (event.pointerType === "touch") return;
      setHovered(pick(event.clientX, event.clientY), event.clientX, event.clientY);
    };
    const onPointerUp = (event: PointerEvent) => {
      const press = down;
      down = null;
      if (!press || press.moved) return;
      const index = pick(event.clientX, event.clientY);
      if (index < 0) return;
      if (event.pointerType === "touch" && hoverIndex.current !== index) {
        // Touch has no hover, so the first tap resolves the mark and the
        // second one opens the letter.
        setHovered(index, event.clientX, event.clientY);
        return;
      }
      const p = points[index];
      saveCamera();
      router.push(`/${p.cohort}/${p.subjectId}`);
    };
    const onPointerLeave = () => setHovered(-1, 0, 0);

    const el = renderer.domElement;
    el.style.cursor = "grab";
    el.addEventListener("pointerdown", onPointerDown);
    el.addEventListener("pointermove", onPointerMove);
    el.addEventListener("pointerup", onPointerUp);
    el.addEventListener("pointerleave", onPointerLeave);

    /* --------------------------------------------------------------- camera */

    function saveCamera() {
      try {
        sessionStorage.setItem(
          CAMERA_KEY,
          JSON.stringify({
            p: camera.position.toArray(),
            t: controls.target.toArray(),
          }),
        );
      } catch {
        // A private-mode browser refusing storage is not worth a broken field.
      }
    }
    function readCamera(): { p: number[]; t: number[] } | null {
      try {
        const raw = sessionStorage.getItem(CAMERA_KEY);
        if (!raw) return null;
        const parsed = JSON.parse(raw);
        return Array.isArray(parsed?.p) && Array.isArray(parsed?.t) ? parsed : null;
      } catch {
        return null;
      }
    }
    controls.addEventListener("end", saveCamera);

    /* ----------------------------------------------------------------- loop */

    let published = -1;
    function render() {
      const distance = camera.position.distanceTo(controls.target);
      linkUniforms.uTarget.value.copy(controls.target);
      linkUniforms.uNear.value = 1 - smoothstep(150, 300, distance);

      // Pulling back resolves the chrome, the way a label resolves when you
      // step back from a plate; pushing in dissolves it and leaves the field.
      // Written straight to a custom property rather than React state: this
      // runs every frame, and a setState per frame would re-render the tree
      // for an opacity change. Quantised so a still camera writes nothing.
      const zoom = distance / baseDistance;
      const reveal = Math.round(smoothstep(CHROME_NEAR, CHROME_FAR, zoom) * 100) / 100;
      if (reveal !== published) {
        published = reveal;
        document.documentElement.style.setProperty("--field-reveal", String(reveal));
        // CSS cannot branch on a numeric custom property, and an invisible
        // clickable link over the canvas is a trap, so pointer-events get
        // their own flag. It flips on crossing, not on every frame.
        document.documentElement.dataset.fieldChrome =
          reveal > CHROME_LIVE ? "on" : "off";
      }

      renderer.render(scene, camera);
    }

    let frame = 0;
    function tick() {
      controls.update();
      render();
      frame = requestAnimationFrame(tick);
    }

    if (reduced) {
      // A still image is not motion. What reduced motion asks us to drop is
      // the loop, the damping and the drift — so the field only redraws when
      // the visitor actually moves it.
      controls.addEventListener("change", render);
      render();
    } else {
      frame = requestAnimationFrame(tick);
    }
    setReady(true);

    return () => {
      cancelAnimationFrame(frame);
      // Leaving the field must not leave its camera state stamped on the
      // document for whatever renders next.
      document.documentElement.style.removeProperty("--field-reveal");
      delete document.documentElement.dataset.fieldChrome;
      observer.disconnect();
      el.removeEventListener("pointerdown", onPointerDown);
      el.removeEventListener("pointermove", onPointerMove);
      el.removeEventListener("pointerup", onPointerUp);
      el.removeEventListener("pointerleave", onPointerLeave);
      controls.removeEventListener("end", saveCamera);
      controls.removeEventListener("change", render);
      controls.dispose();
      terrainGeometry.dispose();
      markGeometry.dispose();
      linkGeometry.dispose();
      (terrain.material as THREE.Material).dispose();
      (marks.material as THREE.Material).dispose();
      (affinities.material as THREE.Material).dispose();
      renderer.dispose();
      el.remove();
    };
  }, [points, links, router]);

  const person = hover ? points[hover.index] : null;

  return (
    <div className="field" ref={hostRef} data-ready={ready ? "yes" : "no"}>
      {failed && (
        <p className="field__absent">
          This browser will not open a WebGL context, so the landscape cannot be
          drawn. The archive is listed below instead.
        </p>
      )}
      {person && hover && (
        <p
          className="field__read"
          style={{
            left: `${hover.x}px`,
            top: `${hover.y}px`,
            // Flip the label back over the cursor near the right or bottom
            // edge so it never leaves the viewport.
            transform: `translate(${hover.x > window.innerWidth - 190 ? "calc(-100% - 16px)" : "16px"}, ${
              hover.y > window.innerHeight - 90 ? "calc(-100% - 12px)" : "12px"
            })`,
          }}
        >
          <span>{person.subjectId}</span>
          <span>{EMOTION_LABELS[person.emotion] ?? person.emotion}</span>
          <span>confidence {person.confidence.toFixed(3)}</span>
          <span>{COHORT_LABELS[person.cohort] ?? person.cohort}</span>
        </p>
      )}
    </div>
  );
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}
