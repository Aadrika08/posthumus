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
    /** generated | curated | double-read | published | withdrawn | suppressed */
    status: string;
    draft_text?: string | null;
    reviewed?: boolean;
    /** Cleared to publish: reviewed *and* the automated checks passed. */
    publication_ready?: boolean;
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

/** The threshold below which the model's own reading is not worth much. */
export const UNCERTAIN_BELOW = 0.35;

export interface CorpusStats {
  subjects: number;
  edges: number;
  cohorts: number;
  reviewed: number;
  uncertain: number;
  flagged: number;
}

/** Counted from the committed corpus so the chrome can never drift from it. */
export function corpusStats(): CorpusStats {
  const { subjects, edges } = loadCorpus();
  return {
    subjects: subjects.length,
    edges: edges.length,
    cohorts: new Set(subjects.map((subject) => subject.cohort)).size,
    reviewed: subjects.filter((subject) => subject.letter?.reviewed === true).length,
    uncertain: subjects.filter(
      (subject) => (subject.prediction?.mean_confidence ?? 1) < UNCERTAIN_BELOW,
    ).length,
    flagged: subjects.filter((subject) => subject.letter?.qc_result?.passed === false)
      .length,
  };
}
