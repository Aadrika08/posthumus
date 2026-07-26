import Link from "next/link";

export function SiteHeader() {
  return (
    <header className="site-header">
      <Link className="wordmark" href="/" aria-label="In Memoriam Anonymi, home">
        <span className="wordmark__monogram">IMA / 265</span>
        <span className="wordmark__name">In Memoriam Anonymi</span>
      </Link>
      <nav className="site-nav" aria-label="Primary navigation">
        <Link href="/">Constellation</Link>
        <Link href="/the-model">The model</Link>
        <Link href="/about">About</Link>
        <Link className="site-nav__random" href="/random">
          Meet a stranger
        </Link>
      </nav>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <p>
        A private editorial preview. Generated interpretations, never participant
        testimony.
      </p>
      <p>
        Withdraw or correct:{" "}
        <a href="mailto:hello@aadrikas.space">hello@aadrikas.space</a>
      </p>
    </footer>
  );
}
