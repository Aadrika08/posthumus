import corpus from "@/public/corpus.json";

export interface Citation {
  pi: string;
  institution: string;
  publication: string;
  dataset_url: string;
  license: string;
  redistribution_note: string | null;
}

export interface KinSummary {
  subject_id: string;
  cohort: string;
  similarity: number;
}

export interface Subject {
  subject_id: string;
  cohort: string;
  dataset: string;
  year: number | null;
  institution?: string | null;
  city?: string | null;
  country?: string | null;
  task: string;
  duration_seconds: number;
  n_channels: number;
  sampling_rate: number;
  provenance: Record<string, unknown>;
  citation?: Citation;
  prediction?: {
    dominant_emotion: string;
    mean_confidence: number;
    distribution: Record<string, number>;
    highest_confidence_moment: {
      emotion: string;
      confidence: number;
      t_seconds: number;
    };
    lowest_confidence_moment: {
      emotion: string;
      confidence: number;
      t_seconds: number;
    };
    epoch_coverage: {
      n_epochs: number;
      n_rejected: number;
    };
  };
  letter?: {
    status: string;
    curated_text: string | null;
    curator?: string | null;
  };
  top_kin?: KinSummary[];
}

export interface Edge {
  source: string;
  target: string;
  similarity: number;
  edge_id: string;
}

export interface Corpus {
  schema_version: string;
  subjects: Subject[];
  edges: Edge[];
}

export function loadCorpus(): Corpus {
  return corpus as Corpus;
}
