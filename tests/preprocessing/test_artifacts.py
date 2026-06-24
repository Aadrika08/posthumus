from pipeline.preprocessing.artifacts import (
    counters_artifact_outcome,
    no_ocular_artifact_outcome,
    ocular_ica_deferred_outcome,
)


def test_counters_records_explicit_no_eog_ica_fallback():
    outcome = counters_artifact_outcome()

    assert outcome.status == "skipped_no_ocular_reference"
    assert outcome.components == ()
    assert outcome.scores == ()
    assert outcome.fallback_used is True
    assert "upstream ICA" in outcome.note


def test_artifact_outcome_serializes_without_hidden_runtime_objects():
    assert counters_artifact_outcome().to_dict() == {
        "status": "skipped_no_ocular_reference",
        "components": [],
        "scores": [],
        "fallback_used": True,
        "note": (
            "Counters has no EOG reference channel and documents upstream ICA "
            "cleaning; local amplitude rejection remains active."
        ),
    }


def test_generic_no_ocular_fallback_names_dataset():
    outcome = no_ocular_artifact_outcome("imaginers")

    assert outcome.status == "skipped_no_ocular_reference"
    assert outcome.fallback_used is True
    assert "imaginers has no EOG reference channel" in outcome.note


def test_ocular_ica_deferred_fallback_records_available_channels():
    outcome = ocular_ica_deferred_outcome("lonely", ("vEOG-0", "hEOG-0"))

    assert outcome.status == "skipped_ocular_ica_deferred"
    assert outcome.components == ()
    assert outcome.scores == ()
    assert outcome.fallback_used is True
    assert "vEOG-0, hEOG-0" in outcome.note
    assert "amplitude rejection remains active" in outcome.note
