# tests/corpus/test_fake_corpus.py
from pipeline.corpus.fixtures.fake_corpus import build_fake_corpus
from pipeline.corpus.validator import validate_corpus, validate_semantics


def test_fake_corpus_is_schema_valid():
    validate_corpus(build_fake_corpus())


def test_fake_corpus_is_semantic_valid():
    assert validate_semantics(build_fake_corpus()) == []


def test_fake_corpus_has_three_subjects_and_a_letter():
    doc = build_fake_corpus()
    assert len(doc["subjects"]) == 3
    assert any(s.get("letter") for s in doc["subjects"])
