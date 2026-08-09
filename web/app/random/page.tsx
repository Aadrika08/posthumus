import Link from "next/link";

const FALLBACK = "/listeners/sub-01";

export const metadata = {
  title: "A stranger",
};

export default function RandomPage() {
  return (
    <main className="shell" id="main">
      <section className="section--flush solo">
        <div>
          <p className="tag">A chance encounter</p>
          <h1 className="head head--sm">Sending you toward a stranger</h1>
          <p className="lede">
            One participant chosen without rank, category, or reason — the same
            way the model met all of them.
          </p>
          <p className="tag tag--spaced">
            If the archive does not move you automatically,{" "}
            <Link className="link" href={FALLBACK}>
              open this letter
            </Link>{" "}
            or return to{" "}
            <Link className="link" href="/">
              the field
            </Link>
            .
          </p>
        </div>
      </section>
      <noscript>
        <p className="tag">
          JavaScript is unavailable.{" "}
          <Link className="link" href={FALLBACK}>
            Open a letter.
          </Link>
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
