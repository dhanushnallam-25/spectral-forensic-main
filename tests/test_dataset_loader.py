"""Tests for processed-folder detection and loading under every accepted naming."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data_engine.dataset_loader import (  # noqa: E402
    find_processed_dir, is_processed, load_dataset, load_metadata, processed_files,
)
from data_engine.preprocessing import DataValidationError, validity_mask  # noqa: E402


def _write(folder: Path, t1_name="T1.npy", t2_name="T2.npy", gt_name="ground_truth.npy",
           mask=None, meta_name=None, shape=(6, 5, 4)):
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)
    t1 = rng.random(shape).astype(np.float32) + 0.1
    t2 = rng.random(shape).astype(np.float32) + 0.1
    gt = np.zeros(shape[:2], dtype=np.int64); gt[1, 1] = 3; gt[2, 2] = 1
    np.save(folder / t1_name, t1); np.save(folder / t2_name, t2); np.save(folder / gt_name, gt)
    if mask is not None:
        np.save(folder / "valid_mask.npy", mask)
    if meta_name:
        (folder / meta_name).write_text(json.dumps({"name": "Hermiston"}), encoding="utf-8")
    return t1, t2, gt


@pytest.mark.parametrize("t1_name,t2_name", [
    ("T1.npy", "T2.npy"),
    ("hermiston_t1.npy", "hermiston_t2.npy"),
    ("T1_2004.npy", "T2_2007.npy"),
])
def test_all_naming_schemes_are_detected_and_loaded(tmp_path, t1_name, t2_name):
    t1, t2, gt = _write(tmp_path, t1_name, t2_name)
    assert is_processed(tmp_path)
    l1, l2, lgt = load_dataset(tmp_path)
    assert np.allclose(l1, t1) and np.allclose(l2, t2)
    assert lgt.dtype == np.uint8 and lgt.sum() == 2  # multi-class -> binary


def test_missing_required_array_is_not_processed(tmp_path):
    _write(tmp_path)
    (tmp_path / "ground_truth.npy").unlink()
    assert not is_processed(tmp_path) and processed_files(tmp_path) is None


def test_search_falls_back_to_dataset_hermiston(tmp_path):
    _write(tmp_path / "dataset" / "hermiston")
    dirs = ["dataset/processed", "dataset/hermiston"]
    assert find_processed_dir(tmp_path, dirs) == tmp_path / "dataset" / "hermiston"
    _write(tmp_path / "dataset" / "processed")
    assert find_processed_dir(tmp_path, dirs) == tmp_path / "dataset" / "processed"  # priority order
    assert find_processed_dir(tmp_path / "nowhere", dirs) is None


def test_valid_mask_blanks_invalid_pixels(tmp_path):
    mask = np.ones((6, 5), dtype=bool); mask[0, 0] = mask[4, 3] = False
    _write(tmp_path, mask=mask)
    assert "valid_mask" in processed_files(tmp_path)
    t1, t2, _ = load_dataset(tmp_path)
    assert np.array_equal(validity_mask(t1, t2), mask)


def test_mismatched_ground_truth_is_rejected(tmp_path):
    _write(tmp_path)
    np.save(tmp_path / "ground_truth.npy", np.zeros((3, 3)))
    with pytest.raises(DataValidationError):
        load_dataset(tmp_path)


@pytest.mark.parametrize("meta_name", ["metadata.json", "hermiston_metadata.json"])
def test_metadata_under_either_name(tmp_path, meta_name):
    _write(tmp_path, meta_name=meta_name)
    assert load_metadata(tmp_path)["name"] == "Hermiston"


def test_no_metadata_gives_empty_dict(tmp_path):
    _write(tmp_path)
    assert load_metadata(tmp_path) == {}
