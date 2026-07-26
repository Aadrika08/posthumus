from letters.inputs import build_input_packet


def test_input_packet_omits_sensitive_and_untrustworthy_fields():
    subject = {
        "subject_id": "sub-01",
        "cohort": "lonely",
        "dataset": "OpenNeuro example",
        "year": None,
        "task": "auditory task",
        "duration_seconds": 999,
        "waveform_ref": {"path": "private.edf", "checksum": "secret"},
        "provenance": {"source_recordings": ["/local/private.edf"]},
        "prediction": {
            "dominant_emotion": "neutral",
            "mean_confidence": 0.2,
            "distribution": {
                "amusement": 0.1,
                "inspiration": 0.1,
                "joy": 0.1,
                "tenderness": 0.1,
                "anger": 0.1,
                "fear": 0.1,
                "disgust": 0.1,
                "sadness": 0.1,
                "neutral": 0.2,
            },
            "epoch_coverage": {"n_epochs": 10, "n_rejected": 1},
        },
    }

    packet = build_input_packet(subject)

    assert packet["facts"]["subject_id"] == "sub-01"
    assert "duration" not in packet["facts"]
    assert "waveform_ref" not in str(packet)
    assert "private.edf" not in str(packet)
    assert len(packet["input_hash"]) == 64
    assert packet["variation"]["opening_mode"]


def test_input_hash_is_deterministic():
    subject = {
        "subject_id": "S001",
        "cohort": "imaginers",
        "dataset": "dataset",
        "task": "task",
        "prediction": {
            "dominant_emotion": "joy",
            "mean_confidence": 0.3,
            "distribution": {"joy": 1.0},
            "epoch_coverage": {"n_epochs": 1, "n_rejected": 0},
        },
    }
    assert build_input_packet(subject) == build_input_packet(subject)


def test_source_backed_duration_is_human_readable():
    subject = {
        "subject_id": "S001",
        "cohort": "imaginers",
        "dataset": "dataset",
        "task": "task",
        "duration_seconds": 10614,
        "provenance": {"duration": "EDF header", "source_recordings": ["a", "b"]},
        "prediction": {
            "dominant_emotion": "joy",
            "mean_confidence": 0.3,
            "distribution": {"joy": 1.0},
            "epoch_coverage": {"n_epochs": 1, "n_rejected": 0},
        },
    }
    packet = build_input_packet(subject)
    assert packet["facts"]["duration"] == "about 2 hours 57 minutes"
    assert packet["facts"]["recording_count"] == 2
