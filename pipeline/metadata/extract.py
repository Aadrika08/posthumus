"""Per-subject metadata extraction and distribution aggregation for the four
projection cohorts."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from pipeline.corpus.validator import EMOTION_ORDER
from pipeline.data.evidence import load_compatibility, load_inventory
from pipeline.data.registry import load_registry
from pipeline.data.rights import load_ledger

PROJECTION_DATASETS = ("counters", "imaginers", "listeners", "lonely")

# Short task descriptions used as the per-subject `task` field. Their provenance
# is recorded in the corpus `provenance.task` entry.
TASK_DESCRIPTIONS: dict[str, str] = {
    "counters": "mental arithmetic with intermittent rest blocks (PhysioNet eegmat)",
    "imaginers": (
        "open/close fist or imagine fist movement; 14 baseline/imaged/executed "
        "runs per subject (PhysioNet eegmmidb)"
    ),
    "listeners": "music listening with affective valence and arousal ratings "
    "(OpenNeuro ds002722-27; four MIdAS snapshots)",
    "lonely": (
        "roving auditory oddball with occasional rare social/non-social "
        "complex tones (OpenNeuro ds007827)"
    ),
}

DATASET_NICKS: dict[str, str] = {
    "counters": "PhysioNet eegmat 1.0.0",
    "imaginers": "PhysioNet eegmmidb 1.0.0",
    "listeners": "OpenNeuro ds002722 family (BCMI-MIdAS) 1.0.x",
    "lonely": "OpenNeuro ds007827 (Loneliness EEG) 1.0.0",
}


def subject_id_for_recording(cohort: str, recording_id: str) -> str:
    """Map one recording ID to its stable subject ID for a given cohort."""
    if not recording_id:
        raise ValueError(f"empty recording_id for cohort {cohort!r}")
    if cohort == "counters":
        head = recording_id.split("_", 1)[0]
        if not head:
            raise ValueError(
                f"cannot derive subject_id from recording_id {recording_id!r}"
            )
        return head
    if cohort == "imaginers":
        head, _, _tail = recording_id.rpartition("R")
        if not head:
            raise ValueError(
                f"cannot derive subject_id from recording_id {recording_id!r}"
            )
        return head
    if cohort in {"listeners", "lonely"}:
        parts = recording_id.split("/")
        for part in parts:
            if part.startswith("sub-"):
                return part
        raise ValueError(
            f"cannot derive sub-* subject_id from recording_id {recording_id!r}"
        )
    raise ValueError(f"unknown projection cohort {cohort!r}")


@dataclass(frozen=True)
class CohortMetadata:
    cohort: str
    dataset: str
    year: int | None
    task: str
    n_channels: int
    sampling_rate: float
    institution: str | None
    city: str | None
    country: str | None
    provenance: Mapping[str, str] = field(default_factory=dict)


def cohort_metadata(
    *,
    dataset_id: str,
    registry_path: Path,
    inventory_path: Path,
    compatibility_path: Path,
    ledger_path: Path,
) -> CohortMetadata:
    """Load the dataset-level metadata bundle for one projection cohort."""
    if dataset_id not in PROJECTION_DATASETS:
        raise ValueError(f"unsupported cohort {dataset_id!r}")
    registry = load_registry(registry_path)
    inventory = load_inventory(inventory_path)
    compatibility = load_compatibility(compatibility_path)
    ledger = load_ledger(ledger_path)
    entry = registry[dataset_id]
    inv = inventory[dataset_id]
    compat = compatibility[dataset_id]
    rights = ledger[dataset_id]
    provenance = {
        "task": (
            f"{TASK_DESCRIPTIONS[dataset_id]} — see inventory_report.toml "
            f"({dataset_id}.montage, {dataset_id}.quality_notes)"
        ),
        "year": "not-committed",
        "institution": "not-committed",
        "city": "not-committed",
        "country": "not-committed",
        "dataset": f"{inv.source_url} — rights_ledger.toml {rights.license}",
        "channel_policy": f"channel_compatibility.toml {compat.fallback}",
    }
    return CohortMetadata(
        cohort=dataset_id,
        dataset=entry.source,
        year=None,
        task=TASK_DESCRIPTIONS[dataset_id],
        n_channels=14,
        sampling_rate=128.0,
        institution=None,
        city=None,
        country=None,
        provenance=provenance,
    )


@dataclass(frozen=True)
class SubjectProfile:
    subject_id: str
    cohort: str
    duration_seconds: float
    recording_count: int
    distribution: dict[str, float]
    mean_confidence: float
    epoch_coverage_total: int
    epoch_coverage_rejected: int
    highest_confidence_moment: dict[str, Any]
    lowest_confidence_moment: dict[str, Any]
    source_recordings: tuple[str, ...]

    def dominant_emotion(self) -> str:
        return max(self.distribution, key=lambda emotion: self.distribution[emotion])


def _coerce_distribution(prediction: Mapping[str, Any]) -> dict[str, float]:
    raw = prediction.get("distribution", {})
    out = {emotion: 0.0 for emotion in EMOTION_ORDER}
    for emotion in EMOTION_ORDER:
        out[emotion] = float(raw.get(emotion, 0.0))
    total = sum(out.values())
    if total <= 0:
        raise ValueError("prediction distribution is empty")
    return {emotion: value / total for emotion, value in out.items()}


def _coerce_moment(moment: Mapping[str, Any]) -> dict[str, Any]:
    coerced = {
        "emotion": str(moment.get("emotion")),
        "confidence": float(moment.get("confidence", 0.0)),
        "t_seconds": float(moment.get("t_seconds", 0.0)),
    }
    if moment.get("recording_id"):
        coerced["recording_id"] = str(moment["recording_id"])
    return coerced


def _weighted_moment(
    moments: list[tuple[int, dict[str, Any]]],
) -> dict[str, dict[str, Any]]:
    if not moments:
        raise ValueError("no high/low confidence moments to aggregate")
    high_pool: list[tuple[int, dict[str, Any]]] = []
    low_pool: list[tuple[int, dict[str, Any]]] = []
    for weight, moment in moments:
        if "emotion" not in moment:
            continue
        high_pool.append((weight, moment))
        low_pool.append((weight, moment))
    if not high_pool or not low_pool:
        raise ValueError("predictions are missing confidence moments")
    return {
        "high": max(high_pool, key=lambda item: item[1]["confidence"])[1],
        "low": min(low_pool, key=lambda item: item[1]["confidence"])[1],
    }


def aggregate_subject(
    *,
    subject_id: str,
    cohort: str,
    predictions: Iterable[Mapping[str, Any]],
    source_recordings: Iterable[str],
    source_durations_seconds: Iterable[float] | None = None,
) -> SubjectProfile:
    """Combine multiple recording predictions into one stable subject profile."""
    weights: list[int] = []
    distributions: list[dict[str, float]] = []
    confidences: list[float] = []
    high_moments: list[tuple[int, dict[str, float]]] = []
    low_moments: list[tuple[int, dict[str, float]]] = []
    epochs_total = 0
    epochs_rejected = 0
    prediction_list = list(predictions)
    recording_list = list(source_recordings)
    duration_list = (
        list(source_durations_seconds)
        if source_durations_seconds is not None
        else None
    )
    if len(prediction_list) != len(recording_list):
        raise ValueError("predictions and source_recordings must have equal length")
    if duration_list is None or len(duration_list) != len(prediction_list):
        raise ValueError("source-backed duration is required for every recording")
    duration_seconds = 0.0
    used_recordings: list[str] = []
    for prediction, recording_id, source_duration in zip(
        prediction_list,
        recording_list,
        duration_list,
        strict=True,
    ):
        coverage = prediction.get("epoch_coverage", {})
        weight = int(coverage.get("n_epochs", 0))
        if weight <= 0:
            continue
        weights.append(weight)
        distributions.append(_coerce_distribution(prediction))
        confidences.append(float(prediction.get("mean_confidence", 0.0)))
        high_moment = {
            **prediction["highest_confidence_moment"],
            "recording_id": recording_id,
        }
        low_moment = {
            **prediction["lowest_confidence_moment"],
            "recording_id": recording_id,
        }
        high_moments.append((weight, _coerce_moment(high_moment)))
        low_moments.append((weight, _coerce_moment(low_moment)))
        epochs_total += int(coverage.get("n_epochs", 0))
        epochs_rejected += int(coverage.get("n_rejected", 0))
        if not 0 < float(source_duration):
            raise ValueError(f"{recording_id}: source duration must be positive")
        duration_seconds += float(source_duration)
        used_recordings.append(recording_id)
    if not weights:
        raise ValueError(f"subject {subject_id!r} has no usable recording predictions")
    weight_total = sum(weights)
    distribution = {emotion: 0.0 for emotion in EMOTION_ORDER}
    for weight, per_record in zip(weights, distributions, strict=True):
        for emotion in EMOTION_ORDER:
            distribution[emotion] += per_record[emotion] * weight
    for emotion in EMOTION_ORDER:
        distribution[emotion] /= weight_total
    distribution_total = sum(distribution.values())
    if distribution_total <= 0:
        raise ValueError(f"subject {subject_id!r} produced empty aggregated distribution")
    distribution = {
        emotion: value / distribution_total for emotion, value in distribution.items()
    }
    selected_high, selected_low = _weighted_moment(high_moments), _weighted_moment(
        low_moments,
    )
    return SubjectProfile(
        subject_id=subject_id,
        cohort=cohort,
        duration_seconds=round(duration_seconds, 6),
        recording_count=len(weights),
        distribution=distribution,
        mean_confidence=round(
            sum(confidences[i] * weights[i] for i in range(len(weights))) / weight_total,
            9,
        ),
        epoch_coverage_total=epochs_total,
        epoch_coverage_rejected=epochs_rejected,
        highest_confidence_moment=selected_high["high"],
        lowest_confidence_moment=selected_low["low"],
        source_recordings=tuple(sorted(used_recordings)),
    )


def subject_dict(
    profile: SubjectProfile,
    meta: CohortMetadata,
    *,
    citation: dict[str, Any],
) -> dict[str, Any]:
    """Render a profile + dataset metadata as a schema-valid subject dict."""
    return {
        "corpus_id": f"{meta.cohort}/{profile.subject_id}",
        "subject_id": profile.subject_id,
        "cohort": meta.cohort,
        "dataset": meta.dataset,
        "year": meta.year,
        "institution": meta.institution,
        "city": meta.city,
        "country": meta.country,
        "task": meta.task,
        "duration_seconds": profile.duration_seconds,
        "n_channels": meta.n_channels,
        "sampling_rate": meta.sampling_rate,
        "provenance": {
            **meta.provenance,
            "subject_id_strategy": (
                f"subject_id_for_recording({meta.cohort!r}, recording_id)"
            ),
            "source_recordings": list(profile.source_recordings),
            "duration": (
                "sum of source_duration_seconds read from each EDF/BDF header "
                "during preprocessing; see prediction artifacts"
            ),
            "dataset_nick": DATASET_NICKS[meta.cohort],
        },
        "citation": citation,
        "prediction": {
            "dominant_emotion": profile.dominant_emotion(),
            "distribution": profile.distribution,
            "mean_confidence": profile.mean_confidence,
            "highest_confidence_moment": profile.highest_confidence_moment,
            "lowest_confidence_moment": profile.lowest_confidence_moment,
            "epoch_coverage": {
                "n_epochs": profile.epoch_coverage_total,
                "n_rejected": profile.epoch_coverage_rejected,
            },
        },
    }


def citation_for(cohort: str) -> dict[str, Any]:
    """Return a schema-valid citation stub for a projection cohort."""
    citations = {
        "counters": {
            "pi": "Zyma, Tukaev, Seleznov",
            "institution": "Kyiv Academic University",
            "publication": (
                "Zyma et al., 2019, EEG During Mental Arithmetic Tasks Dataset"
            ),
            "dataset_url": "https://physionet.org/content/eegmat/1.0.0/",
            "license": "ODC-By 1.0",
            "redistribution_note": (
                "Attribute PhysioNet, Zyma, Tukaev, and Seleznov."
            ),
        },
        "imaginers": {
            "pi": "Schalk, Leuthardt",
            "institution": "Washington University / Wadsworth",
            "publication": "Schalk et al., 2004, BCI2000",
            "dataset_url": "https://physionet.org/content/eegmmidb/1.0.0/",
            "license": "ODC-By 1.0",
            "redistribution_note": "Attribute PhysioNet and the original authors.",
        },
        "listeners": {
            "pi": "Daly et al.",
            "institution": "University of Reading",
            "publication": (
                "Daly et al., MIdAS affective music series (OpenNeuro ds002722)"
            ),
            "dataset_url": "https://openneuro.org/datasets/ds002722",
            "license": "CC0 1.0 (with README attribution request)",
            "redistribution_note": (
                "Credit the University of Reading rights holders and cite Daly et al."
            ),
        },
        "lonely": {
            "pi": "Bathelt, van Dijk, Otten",
            "institution": "University of Amsterdam",
            "publication": (
                "Bathelt et al., Loneliness EEG — OpenNeuro ds007827"
            ),
            "dataset_url": "https://openneuro.org/datasets/ds007827/versions/1.0.0",
            "license": "CC BY 4.0",
            "redistribution_note": (
                "Credit Bathelt et al., UvA, and OpenNeuro. "
                "Only EEG-derived waveform excerpts are in scope."
            ),
        },
    }
    return dict(citations[cohort])


def load_cohort_metadata(
    *,
    project_root: Path,
) -> dict[str, CohortMetadata]:
    """Load cohort metadata for every projection cohort from committed evidence."""
    data_dir = project_root / "pipeline" / "data"
    out: dict[str, CohortMetadata] = {}
    for cohort in PROJECTION_DATASETS:
        out[cohort] = cohort_metadata(
            dataset_id=cohort,
            registry_path=data_dir / "datasets.toml",
            inventory_path=data_dir / "inventory_report.toml",
            compatibility_path=data_dir / "channel_compatibility.toml",
            ledger_path=data_dir / "rights_ledger.toml",
        )
    return out


def asdict_safe(obj: Any) -> dict[str, Any]:
    """Convert a dataclass mapping to a plain dict (shallow)."""
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    return dict(obj)
