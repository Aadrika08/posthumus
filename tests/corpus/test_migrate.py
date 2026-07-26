from pipeline.corpus.migrate import migrate_to_current
from pipeline.corpus.validator import SCHEMA_VERSION


def test_v1_migration_adds_global_ids_and_discards_ambiguous_edges():
    old = {
        "schema_version": "1.0.0",
        "subjects": [
            {"cohort": "listeners", "subject_id": "sub-01"},
            {"cohort": "lonely", "subject_id": "sub-01"},
        ],
        "edges": [
            {
                "source": "sub-01",
                "target": "sub-02",
                "similarity": 0.9,
                "edge_id": "sub-01--sub-02",
            }
        ],
    }
    migrated = migrate_to_current(old)
    assert migrated["schema_version"] == SCHEMA_VERSION
    assert [subject["corpus_id"] for subject in migrated["subjects"]] == [
        "listeners/sub-01",
        "lonely/sub-01",
    ]
    assert migrated["edges"] == []
