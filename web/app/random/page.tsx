import Link from "next/link";

const FALLBACK = "/listeners/sub-01";

export default function RandomPage() {
  return (
    <main className="random-page page-shell" id="main">
      <div className="random-page__orb" aria-hidden="true">
        <span />
      </div>
      <div className="random-page__copy">
        <p className="eyebrow">A chance encounter</p>
        <h1 className="page-title">Sending you toward a stranger…</h1>
        <p className="lede">
          One light chosen without rank, category, or reason.
        </p>
        <p className="random-page__fallback">
          If the archive does not move you automatically,{" "}
          <Link href={FALLBACK}>open this letter</Link> or return to{" "}
          <Link href="/">the constellation</Link>.
        </p>
      </div>
      <noscript>
        <p className="random-page__fallback">
          JavaScript is unavailable. <Link href={FALLBACK}>Open a letter.</Link>
        </p>
      </noscript>
      <script
        dangerouslySetInnerHTML={{
          __html: `
            (async () => {
              try {
                const response = await fetch('/corpus.json');
                if (!response.ok) throw new Error('corpus fetch failed');
                const subjects = (await response.json()).subjects || [];
                if (!subjects.length) throw new Error('empty corpus');
                const choice = subjects[Math.floor(Math.random() * subjects.length)];
                window.location.replace('/' + choice.cohort + '/' + choice.subject_id);
              } catch (error) {
                window.location.replace('${FALLBACK}');
              }
            })();
          `,
        }}
      />
    </main>
  );
}
