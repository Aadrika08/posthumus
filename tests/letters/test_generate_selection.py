import json

from letters.generate import (
    _all_packet_paths,
    _assert_call_budget,
    _failure_guidance,
    _successful_call_count,
)


def test_all_packet_paths_uses_corpus_identities_not_directory_glob(tmp_path):
    corpus = {
        "subjects": [
            {"cohort": "listeners", "subject_id": "sub-02"},
            {"cohort": "counters", "subject_id": "Subject00"},
        ]
    }
    corpus_path = tmp_path / "corpus.json"
    corpus_path.write_text(json.dumps(corpus), encoding="utf-8")
    input_root = tmp_path / "inputs"
    (input_root / "listeners").mkdir(parents=True)
    (input_root / "counters").mkdir(parents=True)
    stale = input_root / "listeners" / "stale.response.json"
    stale.write_text("{}", encoding="utf-8")

    selected = _all_packet_paths(corpus_path, input_root)

    assert selected == [
        input_root / "counters" / "Subject00.json",
        input_root / "listeners" / "sub-02.json",
    ]
    assert stale not in selected


def test_failure_guidance_combines_individual_and_similarity_reports(tmp_path):
    qc_root = tmp_path / "qc"
    subject_report = qc_root / "counters" / "Subject00.json"
    subject_report.parent.mkdir(parents=True)
    subject_report.write_text(
        json.dumps({"passed": False, "errors": ["word_count:too long"]}),
        encoding="utf-8",
    )
    (qc_root / "corpus-similarity.json").write_text(
        json.dumps(
            {
                "exact_twelve_word_reuse": {
                    "counters/Subject00": ["one repeated phrase"],
                    "listeners/sub-01": ["one repeated phrase"],
                },
                "similar_pairs": [],
            }
        ),
        encoding="utf-8",
    )

    guidance = _failure_guidance(qc_root)

    assert guidance["counters/Subject00"] == ("word_count:too long",)
    assert "one repeated phrase" in guidance["listeners/sub-01"][0]


def test_failure_guidance_includes_missing_generation_artifacts(tmp_path):
    packet = tmp_path / "inputs" / "lonely" / "sub-99.json"
    packet.parent.mkdir(parents=True)
    packet.write_text("{}", encoding="utf-8")

    guidance = _failure_guidance(
        tmp_path / "qc",
        generated_root=tmp_path / "generated",
        canonical_paths=[packet],
    )

    assert "did not produce" in guidance["lonely/sub-99"][0]


def test_successful_call_budget_counts_only_completed_sessions(tmp_path):
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(
        "\n".join(
            [
                json.dumps({"state": "failed"}),
                json.dumps({"session_id": "ses_1", "state": "generated-qc-pass"}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    assert _successful_call_count(manifest) == 1
    _assert_call_budget(manifest, 2)

    try:
        _assert_call_budget(manifest, 1)
    except RuntimeError as error:
        assert "budget exhausted" in str(error)
    else:
        raise AssertionError("expected exhausted call budget")
