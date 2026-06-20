import { loadCorpus } from "@/lib/corpus";

export function generateStaticParams() {
  return loadCorpus().subjects.map((s) => ({ cohort: s.cohort, id: s.subject_id }));
}

export default async function LetterPage({
  params,
}: {
  params: Promise<{ cohort: string; id: string }>;
}) {
  const { id } = await params;
  const subject = loadCorpus().subjects.find((s) => s.subject_id === id);
  if (!subject) return <main style={{ padding: 40 }}>Not found.</main>;
  return (
    <main style={{ padding: 40, maxWidth: 640 }}>
      <p style={{ fontFamily: "monospace", color: "#888" }}>
        {subject.dataset} · {subject.year ?? "year unknown"} · {subject.task}
      </p>
      <p style={{ fontSize: "1.2rem", lineHeight: 1.7 }}>
        {subject.letter?.curated_text ?? "No letter yet."}
      </p>
      <p style={{ fontFamily: "monospace", color: "#888" }}>
        model: {subject.prediction?.dominant_emotion} @ {subject.prediction?.mean_confidence}
      </p>
    </main>
  );
}
