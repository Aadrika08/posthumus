import Link from "next/link";

import { corpusStats } from "@/lib/corpus";

// The honest headline numbers from docs/releases/v0.3.0-model-card.md. The
// classifier is weak on purpose and the chrome says so on every page.
const ACCURACY = "0.198";
const CHANCE = "0.111";

export function SiteHeader() {
  const stats = corpusStats();

  return (
    <header className="shell">
      <div className="rail">
        <Link className="rail__id" href="/">
          Letters to the Thousand
        </Link>
        <span className="rail__meta">
          <span>
            {stats.subjects} subjects · {stats.edges} affinities
          </span>
          <span>
            accuracy {ACCURACY} · chance {CHANCE}
          </span>
          <span>reviewed {stats.reviewed}</span>
        </span>
        <nav className="rail__nav" aria-label="Sections">
          <Link className="rail__link" href="/">
            The field
          </Link>
          <Link className="rail__link" href="/uncertain">
            Uncertain
          </Link>
          <Link className="rail__link" href="/the-model">
            The model
          </Link>
          <Link className="rail__link" href="/about">
            About
          </Link>
          <Link className="rail__link" href="/random">
            A stranger
          </Link>
        </nav>
      </div>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="shell">
      <div className="foot">
        <p>
          Private preview. Every letter here is a generated, unreviewed AI
          draft. It is not participant testimony, not a diagnosis, and not
          publication-ready.
        </p>
        <p>
          Participants are anonymous contributors to open EEG datasets and did
          not write, review, or consent to any letter. To request correction or
          withdrawal, write to{" "}
          <a className="link" href="mailto:hello@aadrikas.space">
            hello@aadrikas.space
          </a>
          .
        </p>
      </div>
    </footer>
  );
}
