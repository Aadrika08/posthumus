import Link from "next/link";

import FieldIndex from "@/components/FieldIndex";
import Terrain from "@/components/Terrain";
import { loadCorpus } from "@/lib/corpus";
import { buildFieldLayout } from "@/lib/layout";

// The layout runs here, in the server component, which under `output: export`
// means it runs exactly once at build time and the 265 coordinates are baked
// into the static HTML. Nothing about the field is computed from a clock or a
// random seed, so the same person is always in the same place.
export default function Home() {
  const { points, links } = buildFieldLayout(loadCorpus());

  return (
    <main className="field-page" id="main">
      <h1 className="visually-hidden">
        Letters to the Thousand — {points.length} anonymous participants, drawn
        as a landscape of the model&apos;s own uncertainty
      </h1>
      <Terrain links={links} points={points} />

      {/* Resolves as the camera pulls back and dissolves as it pushes in —
          see --field-reveal, written per frame by Terrain. The wording is the
          same as SiteHeader's nav, so the archive is named the same way here
          as it is on every other page. */}
      <nav aria-label="The archive" className="field-chrome">
        <p className="field-chrome__links">
          <Link href="/about">About</Link>
          <Link href="/the-model">The model</Link>
          <Link href="/uncertain">The uncertain</Link>
          <Link href="/random">A stranger</Link>
        </p>
        <p className="field-chrome__credit">
          Made by aadrika
          <a href="mailto:hello@aadrikas.space">hello@aadrikas.space</a>
        </p>
      </nav>

      <FieldIndex points={points} />
    </main>
  );
}
