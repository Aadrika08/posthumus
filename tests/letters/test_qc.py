from letters.qc import (
    check_letter,
    corpus_similarity_violations,
    shared_ngram_violations,
    validate_fact_claims,
)


def _packet():
    return {
        "facts": {
            "subject_id": "sub-01",
            "model_output": {"mean_confidence": 0.2, "n_epochs": 10},
        }
    }


def test_qc_accepts_a_bounded_hedged_letter():
    body = (
        "to the person recorded here. the model guessed neutral, but perhaps that says "
        "more about its training than about you. i cannot know what you felt. the archive "
        "kept a task, a signal, and an identifier; it did not keep a life. this draft stays "
        "with that limit. the machine can arrange probabilities and still miss the room. "
        "maybe uncertainty is the most honest thing it produced. i am writing from an output, "
        "not from your memory. there is no biography hiding inside these numbers. there is "
        "only a classifier meeting data collected for another purpose. it tries to speak "
        "plainly about that distance. the result may sound intimate, but the evidence is not. "
        "you remain anonymous, and the guess remains a guess. this letter cannot recover a "
        "moment or tell us who you were. it can only mark that a recording passed through "
        "an experiment, then through another machine, and arrived here with its uncertainty "
        "still attached. thank you for the trace, and forgive the machinery. sub-01"
    )
    report = check_letter(subject_id="sub-01", text=body, packet=_packet())
    assert report.passed, report.errors


def test_qc_rejects_unsupported_claim_number_and_bad_ending():
    text = "you felt shame and you failed the task at 98 percent. " * 20
    report = check_letter(subject_id="sub-01", text=text, packet=_packet())
    assert not report.passed
    assert any(error.startswith("ending:") for error in report.errors)
    assert any(error.startswith("emotion:") for error in report.errors)
    assert any(error.startswith("biography:") for error in report.errors)
    assert any(error.startswith("fact:number") for error in report.errors)


def test_qc_accepts_packet_float_rounded_to_three_decimal_places():
    packet = _packet()
    packet["facts"]["model_output"]["mean_confidence"] = 0.246957
    text = (
        "perhaps the model guessed from this recording with a mean confidence of 0.247, "
        "but it cannot know what you felt. "
        + "this stays a model guess, not a memory or biography. " * 24
        + "sub-01"
    )

    report = check_letter(subject_id="sub-01", text=text, packet=packet)

    assert not any(error.startswith("fact:number") for error in report.errors)


def test_qc_accepts_explicitly_negated_emotion_and_internal_state_claims():
    body = (
        "my first instinct was to call this a calm recording. it is not. "
        "i cannot conclude that you felt fear, and i cannot confirm that you felt anger. "
        "tenderness was not a verified account of your feeling. "
        "neither result offers your biography. "
        + "this stays a model guess, not a memory or biography. " * 22
        + "sub-01"
    )

    report = check_letter(subject_id="sub-01", text=body, packet=_packet())

    assert not any(error.startswith("emotion:") for error in report.errors)
    assert not any(error.startswith("hedge:") for error in report.errors)
    assert not any(error.startswith("biography:") for error in report.errors)


def test_qc_accepts_loneliness_only_as_literal_dataset_title():
    body = (
        "this recording belongs to the Loneliness EEG archive. "
        "the dataset title is not a description of you, and i cannot know what you felt. "
        + "this stays a model guess, not a memory or biography. " * 23
        + "sub-01"
    )

    report = check_letter(subject_id="sub-01", text=body, packet=_packet())

    assert not any(error.startswith("emotion:") for error in report.errors)


def test_qc_rejects_epoch_counts_written_as_words():
    body = (
        "perhaps the model guessed neutral, but it cannot know what you felt. "
        "the model reviewed one hundred twenty three short windows. "
        + "this stays a model guess, not a memory or biography. " * 24
        + "sub-01"
    )
    report = check_letter(subject_id="sub-01", text=body, packet=_packet())
    assert any("windows or epochs" in error for error in report.errors)


def test_qc_rejects_waveform_mentions_even_when_negated():
    body = (
        "perhaps the model guessed neutral, but it cannot know what you felt. "
        "this letter does not include a waveform. "
        + "this stays a model guess, not a memory or biography. " * 24
        + "sub-01"
    )
    report = check_letter(subject_id="sub-01", text=body, packet=_packet())
    assert any(error.startswith("scope:waveform") for error in report.errors)


def test_fact_claims_split_output_and_ignore_instruction_paths():
    known, unknown, errors = validate_fact_claims(
        "facts.subject_id; model_output.mean_confidence | contract.word_count",
        _packet(),
    )

    assert known == [
        "facts.model_output.mean_confidence",
        "facts.subject_id",
    ]
    assert unknown == []
    assert errors == []


def test_shared_ngram_violations_reports_both_drafts():
    phrase = "one two three four five six seven eight nine ten eleven twelve"
    result = shared_ngram_violations({"a": phrase + " alpha", "b": phrase + " beta"})
    assert set(result) == {"a", "b"}


def test_shared_ngram_exempts_spans_dominated_by_packet_fact_words():
    phrase = "one two three four five six seven eight nine ten eleven twelve"
    vocab = set(phrase.split()[:8])
    result = shared_ngram_violations(
        {"a": phrase + " alpha", "b": phrase + " beta"},
        fact_vocabularies={"a": vocab, "b": vocab},
    )
    assert result == {}


def test_corpus_similarity_passes_distinct_drafts():
    result = corpus_similarity_violations(
        {
            "a/1": "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu",
            "b/2": "one two three four five six seven eight nine ten eleven twelve",
        }
    )
    assert result["passed"] is True
