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
  corpus_id: string;
  subject_id: string;
  cohort: string;
  similarity: number;
}

export interface Subject {
  corpus_id: string;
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
      recording_id: string;
    };
    lowest_confidence_moment: {
      emotion: string;
      confidence: number;
      t_seconds: number;
      recording_id: string;
    };
    epoch_coverage: {
      n_epochs: number;
      n_rejected: number;
    };
  };
  letter?: {
    status: string;
    draft_text?: string | null;
    reviewed?: boolean;
    model_version?: string | null;
    prompt_version?: string | null;
    text_sha256?: string | null;
    qc_result?: {
      passed: boolean;
      word_count: number;
      errors?: string[];
      warnings?: string[];
    };
  };
  top_kin?: KinSummary[];
}

export interface Edge {
  // Endpoints are globally unique corpus IDs (`<cohort>/<subject_id>`).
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
  // The committed preview artifact is runtime-validated by the corpus build
  // pipeline; JSON imports otherwise retain the shape of the last local file.
  return corpus as unknown as Corpus;
}
