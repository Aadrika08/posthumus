import Link from "next/link";

export function generateStaticParams() {
  return [{}];
}

const FALLBACK = "/listeners/sub-01";

export default function RandomPage() {
  return (
    <main
      style={{
        padding: "40px 24px",
        maxWidth: 640,
        margin: "0 auto",
        fontFamily: "Georgia, serif",
      }}
    >
      <p
        style={{
          color: "#9aa",
          fontFamily: "monospace",
          marginBottom: 4,
        }}
      >
        random / pick a stranger
      </p>
      <h1 style={{ marginTop: 0 }}>Send me a stranger</h1>
      <p style={{ color: "#dadada", lineHeight: 1.7 }}>
        Picking a stranger at random…
      </p>
      <p
        style={{
          color: "#888",
          fontFamily: "monospace",
          fontSize: "0.85rem",
        }}
      >
        If you arrived here without JavaScript, here are five strangers picked
        at build time. <Link href={FALLBACK} style={{ color: "#9fc" }}>Open one</Link>{" "}
        of them, or revisit <Link href="/" style={{ color: "#9fc" }}>the constellation</Link>{" "}
        and choose one yourself.
      </p>
      <noscript>
        <ul>
          <li>
            <Link href="/listeners/sub-01" style={{ color: "#9fc" }}>
              listeners/sub-01
            </Link>
          </li>
          <li>
            <Link href="/imaginers/S001" style={{ color: "#9fc" }}>
              imaginers/S001
            </Link>
          </li>
          <li>
            <Link href="/counters/Subject00" style={{ color: "#9fc" }}>
              counters/Subject00
            </Link>
          </li>
          <li>
            <Link href="/lonely/sub-01" style={{ color: "#9fc" }}>
              lonely/sub-01
            </Link>
          </li>
          <li>
            <Link href="/listeners/sub-08" style={{ color: "#9fc" }}>
              listeners/sub-08
            </Link>
          </li>
        </ul>
      </noscript>
      <script
        dangerouslySetInnerHTML={{
          __html: `
            (async () => {
              try {
                const res = await fetch('/corpus.json');
                if (!res.ok) throw new Error('corpus fetch failed');
                const corpus = await res.json();
                const subjects = corpus.subjects || [];
                if (!subjects.length) throw new Error('no subjects');
                const choice = subjects[Math.floor(Math.random() * subjects.length)];
                window.location.replace('/' + choice.cohort + '/' + choice.subject_id);
              } catch (err) {
                window.location.replace('${FALLBACK}');
              }
            })();
          `,
        }}
      />
    </main>
  );
}