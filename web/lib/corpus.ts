import corpus from "@/public/corpus.json";

export interface Subject {
  subject_id: string;
  cohort: string;
  dataset: string;
  year: number | null;
  task: string;
  duration_seconds: number;
  prediction?: {
    dominant_emotion: string;
    mean_confidence: number;
    distribution: Record<string, number>;
  };
  letter?: { status: string; curated_text: string | null };
}

export interface Corpus {
  schema_version: string;
  subjects: Subject[];
  edges: { source: string; target: string; similarity: number; edge_id: string }[];
}

export function loadCorpus(): Corpus {
  return corpus as Corpus;
}
