"""Tests for band clubbing, cause attribution and DecisionAgent.explain_pixel."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data_engine.factor_analysis import (  # noqa: E402
    CAUSES, DOMAIN_PROFILES, FACTOR_NAMES, attribute_cause, club_bands, group_bands,
)
from data_engine.preprocessing import preprocess_with_report  # noqa: E402
from mesa_system.investigation_model import run_full_investigation  # noqa: E402
from research_module.synthetic_generator import make_synthetic_pair  # noqa: E402


def _pct_sum(causes):
    return sum(p for _, p in causes)


# ------------------------------------------------------------------ preprocessing
def test_kept_band_idx_tracks_dropped_constant_bands():
    rng = np.random.default_rng(0)
    t1 = rng.random((6, 6, 8)); t2 = rng.random((6, 6, 8))
    t1[:, :, [2, 5]] = 0.3; t2[:, :, [2, 5]] = 0.3
    _, t2c, _, report = preprocess_with_report(t1, t2)
    assert report.kept_band_idx == [0, 1, 3, 4, 6, 7]
    assert report.as_dict()["kept_band_idx"] == [0, 1, 3, 4, 6, 7]
    assert t2c.shape[2] == len(report.kept_band_idx)


def test_kept_band_idx_is_identity_when_nothing_dropped():
    t = np.random.default_rng(1).random((4, 4, 5))
    *_, report = preprocess_with_report(t, t + 0.1, drop_constant_bands=False)
    assert report.kept_band_idx == list(range(5))


# ------------------------------------------------------------------ club_bands
def test_full_hyperion_grouping_uses_documented_ranges():
    groups = group_bands(242)
    assert groups["factor_vis"].tolist() == list(range(7, 35))
    assert groups["factor_red_edge"].tolist() == list(range(35, 57))
    assert groups["factor_nir"].tolist() == list(range(76, 95))
    assert groups["factor_swir1"].tolist() == list(range(95, 180))
    assert groups["factor_swir2"].tolist() == list(range(180, 224))
    used = np.concatenate(list(groups.values()))
    for lo, hi in ((0, 6), (57, 75), (224, 241)):
        assert not np.any((used >= lo) & (used <= hi))


def test_club_bands_242_direction_and_range():
    h, w = 5, 4
    t1 = np.full((h, w, 242), 0.2, dtype=np.float32)
    t2 = t1.copy()
    t2[:, :, 76:95] = 0.6   # NIR up
    t2[:, :, 7:35] = 0.1    # VIS down
    f = club_bands(t1, t2)
    assert set(f) == set(FACTOR_NAMES)
    for arr in f.values():
        assert arr.shape == (h, w) and arr.min() >= -1 and arr.max() <= 1
    assert np.allclose(f["factor_nir"], (0.6 - 0.2) / 0.8)
    assert np.allclose(f["factor_vis"], (0.1 - 0.2) / 0.3)
    assert np.allclose(f["factor_swir1"], 0.0)


def test_club_bands_respects_kept_band_idx_after_drops():
    # Keep only Hyperion bands 76..94 (NIR) and 180..223 (SWIR-2).
    kept = list(range(76, 95)) + list(range(180, 224))
    t1 = np.full((3, 3, len(kept)), 0.2); t2 = t1.copy()
    t2[:, :, :19] = 0.4
    f = club_bands(t1, t2, kept_band_idx=kept, bands_in=242)
    assert np.allclose(f["factor_nir"], 0.2 / 0.6)
    assert np.allclose(f["factor_swir2"], 0.0)
    assert np.allclose(f["factor_vis"], 0.0)  # no member bands -> zeros


def test_club_bands_reduced_cube_falls_back_proportionally():
    groups = group_bands(60)
    assert all(groups[name].size > 0 for name in FACTOR_NAMES)
    order = [groups[name].min() for name in FACTOR_NAMES]
    assert order == sorted(order)  # VIS -> SWIR-2 in wavelength order
    t1 = np.random.default_rng(2).random((6, 6, 60)); t2 = t1 * 1.5
    f = club_bands(t1, t2)
    for arr in f.values():
        assert arr.min() >= -1 and arr.max() <= 1 and np.all(arr > 0)


def test_mismatched_kept_band_idx_is_rejected():
    t = np.ones((2, 2, 4))
    with pytest.raises(ValueError):
        club_bands(t, t, kept_band_idx=[0, 1, 2])


# ------------------------------------------------------------------ attribute_cause
GREENING = {"vis": -0.3, "red_edge": 0.3, "nir": 0.4, "swir1": -0.2, "swir2": -0.1}
HARVEST = {"vis": 0.4, "red_edge": -0.3, "nir": -0.4, "swir1": 0.1, "swir2": 0.4}


def test_real_change_flag_only_for_genuine_verdict():
    assert attribute_cause(1, GREENING, 0.6)["real_change"] == "YES"
    for verdict in (0, 2, 3):
        assert attribute_cause(verdict, GREENING, 0.6)["real_change"] == "NO"


def test_causes_ranked_sum_to_100_for_every_domain():
    for domain in DOMAIN_PROFILES:
        for factors in (GREENING, HARVEST, {k: 0.0 for k in GREENING}):
            out = attribute_cause(1, factors, 0.5, domain)
            pcts = [p for _, p in out["causes"]]
            assert np.isclose(sum(pcts), 100.0)
            assert pcts == sorted(pcts, reverse=True)
            assert {c for c, _ in out["causes"]} == set(CAUSES)


def test_rules_point_to_the_expected_cause():
    assert attribute_cause(1, GREENING, 0.3)["causes"][0][0] == "Active Crop Growth / Greening"
    assert attribute_cause(1, HARVEST, 0.3)["causes"][0][0] == "Crop Harvesting / Transition to Bare Soil"
    wet = {"vis": -0.05, "red_edge": 0.0, "nir": 0.05, "swir1": -0.5, "swir2": -0.4}
    assert attribute_cause(1, wet, 0.2)["causes"][0][0] == "Irrigation / Soil Moisture Change"


def test_attribution_is_deterministic_and_accepts_prefixed_keys():
    prefixed = {f"factor_{k}": v for k, v in GREENING.items()}
    assert attribute_cause(1, GREENING, 0.4) == attribute_cause(1, prefixed, 0.4)


def test_unknown_domain_is_rejected():
    with pytest.raises(ValueError):
        attribute_cause(1, GREENING, 0.5, domain="Ocean")


# ------------------------------------------------------------------ explain_pixel
@pytest.fixture(scope="module")
def result():
    t1, t2, _, _ = make_synthetic_pair(height=60, width=60, bands=20, seed=1)
    return run_full_investigation(t1, t2)


def test_spectral_agent_posts_sam_and_factor_extras(result):
    assert result["sam"].max() > 0  # was always zeros before
    log_names = {entry["evidence"] for entry in result["exchange_log"]}
    assert set(FACTOR_NAMES) <= log_names


def test_explain_pixel_yes_and_no(result):
    agent = result["decision_agent"]
    verdict = result["classification_map"]
    seen = set()
    for code in (1, 0, 2, 3):
        hits = np.argwhere(verdict == code)
        if not hits.size:
            continue
        r, c = map(int, hits[0])
        info = agent.explain_pixel(r, c)
        seen.add(code)
        assert info["pixel"] == (r, c) and info["verdict_id"] == code
        assert info["real_change"] == ("YES" if code == 1 else "NO")
        assert info["explanation"].startswith(f"REAL CHANGE: {info['real_change']}")
        assert np.isclose(info["final_score"], result["final_score"][r, c], atol=1e-4)
        assert np.isclose(sum(e["contribution"] for e in info["evidence_breakdown"]),
                          info["final_score"], atol=1e-3)
        assert set(info["spectral_factors"]) == set(FACTOR_NAMES)
        assert np.isclose(_pct_sum(info["causes"]), 100.0)
    assert {0, 1} <= seen


def test_explain_pixel_rejects_out_of_bounds(result):
    with pytest.raises(IndexError):
        result["decision_agent"].explain_pixel(60, 0)


def test_explain_pixel_without_spectral_agent():
    t1, t2, _, _ = make_synthetic_pair(height=40, width=40, bands=20, seed=3)
    res = run_full_investigation(t1, t2, {"enabled_agents": ["temporal", "spatial"]})
    info = res["decision_agent"].explain_pixel(5, 5)
    assert info["causes"] == [] and info["spectral_factors"] == {}
    assert info["real_change"] in ("YES", "NO")
