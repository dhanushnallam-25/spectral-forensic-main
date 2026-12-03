"""Physical factor clubbing of EO-1 Hyperion bands and deterministic cause attribution.

Pure NumPy, rule-based (symbolic). No machine learning, no Mesa dependency.

Band clubbing
-------------
Hyperion records 242 bands over roughly 400-2500 nm. Bands 0..6, 57..75 and
224..241 (0-based) are uncalibrated or sit in water-absorption windows, so they
are skipped. The rest are grouped into five physical factors:

    factor_vis       7..34    ~426-700 nm    visible: chlorophyll and surface albedo
    factor_red_edge  35..56   ~701-915 nm    red edge: early canopy vigour
    factor_nir       76..94   ~915-1100 nm   NIR plateau: high biomass
    factor_swir1     95..179  ~1100-1950 nm  SWIR-1: canopy and soil water content
    factor_swir2     180..223 ~1950-2400 nm  SWIR-2: soil minerals, tillage, dry residue

For each factor the mean reflectance of its member bands is taken on each date,
and the bitemporal shift is the normalised difference

    delta = (mean_T2 - mean_T1) / (|mean_T1| + |mean_T2|)

which is bounded in [-1, 1] by construction (|a - b| <= |a| + |b|), keeps the
direction of change, and does not depend on any scene-wide statistic.

Cause attribution
-----------------
attribute_cause() scores five agricultural outcomes with fixed, readable rules
over the five factor deltas and the spectral evidence score, then normalises the
scores to percentages. They are rule-alignment shares, NOT probabilities.

SWIR-1 sign convention: liquid water absorbs SWIR-1, so *more* water means
*lower* SWIR-1 reflectance. The rules therefore read moisture as -delta_swir1
("moisture up" = SWIR-1 reflectance down).
"""
from __future__ import annotations

import numpy as np

from .preprocessing import EPS, DataValidationError, validate_pair

HYPERION_BANDS = 242

# Inclusive 0-based Hyperion band ranges for each physical factor.
FACTOR_BANDS: dict[str, tuple[int, int]] = {
    "factor_vis": (7, 34),
    "factor_red_edge": (35, 56),
    "factor_nir": (76, 94),
    "factor_swir1": (95, 179),
    "factor_swir2": (180, 223),
}
FACTOR_NAMES = tuple(FACTOR_BANDS)
FACTOR_MEANINGS = {
    "factor_vis": "visible (~426-700 nm): chlorophyll and surface albedo shift",
    "factor_red_edge": "red edge (~701-915 nm): early canopy vigour shift",
    "factor_nir": "NIR plateau (~915-1100 nm): biomass shift",
    "factor_swir1": "SWIR-1 (~1100-1950 nm): canopy and soil water shift",
    "factor_swir2": "SWIR-2 (~1950-2400 nm): soil, tillage and dry residue shift",
}
SKIPPED_BANDS = ((0, 6), (57, 75), (224, 241))

CAUSES = (
    "Active Crop Growth / Greening",
    "Crop Harvesting / Transition to Bare Soil",
    "Crop Rotation / Species Change",
    "Irrigation / Soil Moisture Change",
    "Crop Stress / Senescence / Drying",
)

# Domain profiles: fixed multipliers applied to each cause's rule score.
DOMAIN_PROFILES: dict[str, dict[str, float]] = {
    "Agricultural Land": {c: 1.0 for c in CAUSES},
    "Vegetation & Irrigation Stress": {
        "Active Crop Growth / Greening": 1.0,
        "Crop Harvesting / Transition to Bare Soil": 0.8,
        "Crop Rotation / Species Change": 0.8,
        "Irrigation / Soil Moisture Change": 1.4,
        "Crop Stress / Senescence / Drying": 1.4,
    },
    "General Land Cover": {
        "Active Crop Growth / Greening": 1.0,
        "Crop Harvesting / Transition to Bare Soil": 1.2,
        "Crop Rotation / Species Change": 0.8,
        "Irrigation / Soil Moisture Change": 0.8,
        "Crop Stress / Senescence / Drying": 0.9,
    },
}


def hyperion_band_positions(n_bands: int, kept_band_idx=None, bands_in: int | None = None) -> np.ndarray:
    """Return the Hyperion band index (0..241) that each of the n_bands columns represents.

    * kept_band_idx given and the original cube had 242 bands: used directly.
    * otherwise the original band positions are spread proportionally over 0..241,
      so a 60-band cube still gets a sensible VIS -> SWIR-2 layout.
    """
    if kept_band_idx is None:
        positions = np.arange(n_bands)
        total = n_bands
    else:
        positions = np.asarray(kept_band_idx, dtype=np.int64).ravel()
        if positions.size != n_bands:
            raise DataValidationError(
                f"kept_band_idx has {positions.size} entries but the cube has {n_bands} bands."
            )
        total = HYPERION_BANDS if bands_in is None else int(bands_in)
    if total == HYPERION_BANDS:
        return positions
    return np.floor((positions + 0.5) * HYPERION_BANDS / max(total, 1)).astype(np.int64)


def group_bands(n_bands: int, kept_band_idx=None, bands_in: int | None = None) -> dict[str, np.ndarray]:
    """Column indices (into the cube's band axis) that belong to each factor."""
    hyperion = hyperion_band_positions(n_bands, kept_band_idx, bands_in)
    return {
        name: np.flatnonzero((hyperion >= lo) & (hyperion <= hi))
        for name, (lo, hi) in FACTOR_BANDS.items()
    }


def club_bands(t1, t2, kept_band_idx=None, bands_in: int | None = None) -> dict[str, np.ndarray]:
    """Five (H, W) bitemporal factor-shift maps in [-1, 1], keyed by FACTOR_NAMES.

    A factor with no member bands (possible on very small cubes) is all zeros.
    """
    validate_pair(t1, t2)
    a = np.asarray(t1, dtype=np.float64)
    b = np.asarray(t2, dtype=np.float64)
    groups = group_bands(a.shape[2], kept_band_idx, bands_in)
    out: dict[str, np.ndarray] = {}
    for name, cols in groups.items():
        if cols.size == 0:
            out[name] = np.zeros(a.shape[:2], dtype=np.float32)
            continue
        m1 = a[:, :, cols].mean(axis=2)
        m2 = b[:, :, cols].mean(axis=2)
        denom = np.abs(m1) + np.abs(m2)
        delta = np.where(denom > EPS, (m2 - m1) / np.maximum(denom, EPS), 0.0)
        out[name] = np.clip(np.nan_to_num(delta), -1.0, 1.0).astype(np.float32)
    return out


def _factor(factors: dict, key: str) -> float:
    for k in (key, f"factor_{key}"):
        if k in factors:
            return float(factors[k])
    raise KeyError(f"Missing factor '{key}' (expected one of {FACTOR_NAMES}).")


def cause_rule_scores(factors: dict, s_score: float) -> dict[str, float]:
    """Raw (un-normalised, non-negative) rule score for each cause."""
    vis, re, nir = _factor(factors, "vis"), _factor(factors, "red_edge"), _factor(factors, "nir")
    sw1, sw2 = _factor(factors, "swir1"), _factor(factors, "swir2")
    moist = -sw1  # water absorbs SWIR-1: moisture up = SWIR-1 reflectance down
    s = float(np.clip(s_score, 0.0, 1.0))

    def up(x):
        return max(x, 0.0)

    def down(x):
        return max(-x, 0.0)

    return {
        # NIR up, red edge up, visible down (chlorophyll absorbs), moisture up
        "Active Crop Growth / Greening": up(nir) + up(re) + down(vis) + up(moist),
        # NIR down, red edge down, SWIR-2 up (exposed soil), visible up (brighter soil)
        "Crop Harvesting / Transition to Bare Soil": down(nir) + down(re) + up(sw2) + up(vis),
        # Strong spectral-shape change: red edge and NIR moving apart, SWIR-1 active
        # (|re - nir| is large only when they move in opposite directions), scaled by S
        "Crop Rotation / Species Change": 2.0 * s * (abs(re - nir) + 0.5 * abs(sw1)),
        # Strong SWIR-1 shift (either sign) with only a moderate NIR shift
        "Irrigation / Soil Moisture Change": max(1.5 * abs(sw1) - 0.5 * abs(nir), 0.0),
        # Moisture down, NIR down, SWIR-2 up (dry residue)
        "Crop Stress / Senescence / Drying": down(moist) + down(nir) + up(sw2),
    }


def attribute_cause(verdict_id: int, factors: dict, s_score: float,
                    domain: str = "Agricultural Land") -> dict:
    """Deterministic verdict flag and ranked cause shares (percent, summing to 100).

    real_change is "YES" only for verdict 1 (genuine change); 0 no change,
    2 noise-suspected and 3 uncertain all give "NO". The causes describe the
    spectral shift at the pixel either way.
    """
    if domain not in DOMAIN_PROFILES:
        raise ValueError(f"Unknown domain '{domain}'. Choose from {list(DOMAIN_PROFILES)}.")
    profile = DOMAIN_PROFILES[domain]
    raw = cause_rule_scores(factors, s_score)
    weighted = {c: raw[c] * profile[c] for c in CAUSES}
    total = sum(weighted.values())
    if total <= EPS:
        shares = {c: 100.0 / len(CAUSES) for c in CAUSES}
    else:
        shares = {c: 100.0 * weighted[c] / total for c in CAUSES}

    # Stable ranking (ties keep CAUSES order), rounded so the list sums to exactly 100.0.
    ranked = sorted(CAUSES, key=lambda c: -shares[c])
    pcts = [round(shares[c], 1) for c in ranked]
    pcts[0] = round(pcts[0] + (100.0 - sum(pcts)), 1)

    return {
        "verdict_id": int(verdict_id),
        "real_change": "YES" if int(verdict_id) == 1 else "NO",
        "domain": domain,
        "causes": list(zip(ranked, pcts)),
        "rule_scores": {c: round(weighted[c], 4) for c in CAUSES},
        "no_dominant_shift": bool(total <= EPS),
    }
