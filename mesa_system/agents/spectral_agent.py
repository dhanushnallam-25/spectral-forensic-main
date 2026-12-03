"""Spectral Agent: did the material's spectral signature change?"""
import numpy as np

from data_engine.factor_analysis import FACTOR_MEANINGS, club_bands, group_bands
from data_engine.preprocessing import normalize01
from data_engine.spectral_analysis import calculate_cva, calculate_sam, candidate_mask, fused_spectral_score
from .base_agent import InvestigatorAgent


class SpectralAgent(InvestigatorAgent):
    name = "Spectral Agent"
    emoji = "🌈"
    role = "Compares each pixel's spectrum across the two dates using SAM (direction) and CVA (magnitude)."
    evidence_key = "spectral"
    stage = 1

    def investigate(self) -> dict:
        m = self.model
        fused = fused_spectral_score(m.t1, m.t2, m.valid)
        cva = calculate_cva(m.t1, m.t2)
        candidates = candidate_mask(cva, self.cfg["spectral"]["candidate_k"], m.valid)
        m.evidence.submit(self.name, "spectral", fused, "fused SAM + CVA spectral difference")
        m.evidence.put_extra(self.name, "cva", np.where(m.valid, cva, 0.0), "raw change magnitude (CVA)")
        m.evidence.put_extra(self.name, "candidate", candidates, "candidate changed pixels")

        # Additive outputs only: the fused evidence above (and therefore G) is unchanged.
        norm_sam = np.where(m.valid, normalize01(calculate_sam(m.t1, m.t2), m.valid), 0.0).astype(np.float32)
        m.evidence.put_extra(self.name, "sam", norm_sam, "normalised spectral angle (SAM)")
        report = m.preprocessing_report
        kept, bands_in = report.kept_band_idx or None, report.bands_in
        for name, arr in club_bands(m.t1, m.t2, kept, bands_in).items():
            m.evidence.put_extra(self.name, name, np.where(m.valid, arr, 0.0).astype(np.float32),
                                 FACTOR_MEANINGS[name])
        band_counts = {k: int(v.size) for k, v in group_bands(m.t1.shape[2], kept, bands_in).items()}

        valid_scores = fused[m.valid]
        return {
            "candidate_pixels": int(candidates.sum()),
            "mean_spectral_score": round(float(valid_scores.mean()), 4) if valid_scores.size else 0.0,
            "factor_band_counts": band_counts,
        }
