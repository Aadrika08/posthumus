import json
from pathlib import Path

import numpy as np

from pipeline.model import train_faced
from pipeline.model.dataset import LabeledFeatureRows
from pipeline.model.faced_labels import StimulusInterval


def _metrics() -> dict:
    return {
        "folds": 2,
        "classes": ["joy", "neutral"],
        "chosen_c_by_subject": {"sub001": 1.0, "sub002": 1.0},
        "overall_accuracy": 0.5,
        "balanced_accuracy": 0.5,
        "expected_calibration_error": 0.25,
        "confusion_matrix": [[1, 1], [1, 1]],
        "classification_report": {"macro avg": {"f1-score": 0.5}},
    }


def test_write_model_card_records_faced_only_limits(tmp_path: Path):
    output = tmp_path / "model-card.md"
    metrics = _metrics()

    train_faced.write_model_card(
        output_path=output,
        metrics=metrics,
        sensitivity_metrics=metrics,
        labeled_epoch_count=4,
    )

    text = output.read_text()
    assert "# v0.3.0 model card" in text
    assert "FACED-only validation" in text
    assert "No independent cross-dataset accuracy" in text
    assert "native logistic softmax probabilities" in text
    assert "fixed C=1.0" in text
    assert "Macro F1" in text
    assert "Expected calibration error" in text
    assert "Confusion matrix" in text


def test_main_blocks_missing_faced_data_zip(tmp_path: Path, capsys):
    code_zip = tmp_path / "Code.zip"
    code_zip.write_bytes(b"fake")

    code = train_faced.main(
        [
            "--raw-root",
            str(tmp_path / "raw"),
            "--code-zip",
            str(code_zip),
            "--model-card",
            str(tmp_path / "model-card.md"),
            "--bundle-dir",
            str(tmp_path / "pipeline" / "model_bundle" / "v0.3.0"),
            "--manifest",
            str(tmp_path / "manifest.json"),
        ],
    )

    assert code == 2
    assert "FACED Data.zip is missing" in capsys.readouterr().out


def test_train_and_report_writes_card_manifest_and_loadable_bundle(
    tmp_path: Path,
    monkeypatch,
):
    raw_root = tmp_path / "raw"
    data_zip = raw_root / "faced" / "Data.zip"
    code_zip = tmp_path / "Code.zip"
    model_card = tmp_path / "docs" / "releases" / "model-card.md"
    bundle_dir = tmp_path / "pipeline" / "model_bundle" / "v0.3.0"
    manifest = tmp_path / "docs" / "releases" / "manifest.json"
    data_zip.parent.mkdir(parents=True)
    data_zip.write_bytes(b"fake")
    code_zip.write_bytes(b"fake")

    class FakeFacedAdapter:
        def discover(self, dataset_root: Path) -> list[Path]:
            assert dataset_root == raw_root / "faced"
            return [
                Path("Data/sub001/data.bdf"),
                Path("Data/sub002/data.bdf"),
            ]

        def recording_id(self, path: Path, raw_root_arg: Path) -> str:
            assert raw_root_arg == raw_root
            return path.parent.name

    def fake_rows(subject_id: str, result, intervals) -> LabeledFeatureRows:
        if subject_id == "sub001":
            features = np.array([[0.0, 0.0], [0.1, 0.1]], dtype=float)
            labels = ("joy", "joy")
        else:
            features = np.array([[1.0, 1.0], [1.1, 1.1]], dtype=float)
            labels = ("neutral", "neutral")
        return LabeledFeatureRows(
            features=features,
            labels=labels,
            groups=(subject_id, subject_id),
            audit={"subject_id": subject_id, "labeled_epochs": 2},
        )

    monkeypatch.setattr(train_faced, "FacedAdapter", FakeFacedAdapter)
    monkeypatch.setattr(train_faced, "verify_official_code_zip", lambda path: None)
    monkeypatch.setattr(
        train_faced,
        "load_faced_subject_intervals",
        lambda path, subject_id: (
            StimulusInterval(1, "joy", 10.0, 40.0),
            StimulusInterval(2, "neutral", 50.0, 80.0),
        ),
    )
    monkeypatch.setattr(
        train_faced,
        "process_faced_recording",
        lambda path, root: (object(), object()),
    )
    monkeypatch.setattr(train_faced, "build_labeled_feature_rows", fake_rows)
    def fake_loso(features, labels, groups, c_grid):
        assert c_grid == (1.0,)
        return _metrics()

    monkeypatch.setattr(train_faced, "run_loso_logistic_regression", fake_loso)

    code = train_faced.train_and_report(
        raw_root=raw_root,
        code_zip=code_zip,
        model_card=model_card,
        bundle_dir=bundle_dir,
        manifest=manifest,
        project_root=tmp_path,
    )

    assert code == 0
    assert "# v0.3.0 model card" in model_card.read_text()
    assert (bundle_dir / "model.pkl").exists()
    payload = json.loads(manifest.read_text())
    assert payload["bundle_path"] == "pipeline/model_bundle/v0.3.0/model.pkl"
    assert len(payload["sha256"]) == 64
    assert payload["metrics"]["macro_f1"] == 0.5
