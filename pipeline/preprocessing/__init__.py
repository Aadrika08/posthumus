"""Shared EEG preprocessing pipeline."""

from pipeline.preprocessing.config import DEFAULT_CONFIG, PreprocessingConfig
from pipeline.preprocessing.stages import PreprocessingResult, preprocess_raw

__all__ = [
    "DEFAULT_CONFIG",
    "PreprocessingConfig",
    "PreprocessingResult",
    "preprocess_raw",
]
