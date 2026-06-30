"""Artifact-cleaning outcomes shared by adapters and QA."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ArtifactOutcome:
    status: str
    components: tuple[int, ...]
    scores: tuple[float, ...]
    fallback_used: bool
    note: str

    def to_dict(self) -> dict:
        return asdict(self) | {
            "components": list(self.components),
            "scores": list(self.scores),
        }


def counters_artifact_outcome() -> ArtifactOutcome:
    return ArtifactOutcome(
        status="skipped_no_ocular_reference",
        components=(),
        scores=(),
        fallback_used=True,
        note=(
            "Counters has no EOG reference channel and documents upstream ICA "
            "cleaning; local amplitude rejection remains active."
        ),
    )


def no_ocular_artifact_outcome(dataset_id: str) -> ArtifactOutcome:
    return ArtifactOutcome(
        status="skipped_no_ocular_reference",
        components=(),
        scores=(),
        fallback_used=True,
        note=(
            f"{dataset_id} has no EOG reference channel; local amplitude "
            "rejection remains active."
        ),
    )


def ocular_ica_deferred_outcome(
    dataset_id: str,
    ocular_channels: tuple[str, ...],
) -> ArtifactOutcome:
    return ArtifactOutcome(
        status="skipped_ocular_ica_deferred",
        components=(),
        scores=(),
        fallback_used=True,
        note=(
            f"{dataset_id} exposes EOG-like channels "
            f"({', '.join(ocular_channels)}), but automated ocular ICA is "
            "not part of the validated v0.2 adapter path; local amplitude "
            "rejection remains active."
        ),
    )
