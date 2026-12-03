"""Decision Agent: combines all evidence and reports a verdict per candidate pixel.

Genuine-change support (weighted, interpretable, no machine learning):

    G = 0.30 S + 0.20 W + 0.20 T + 0.20 P + 0.10 (1 - N)

S spectral, W wavelet, T temporal, P spatial consistency, N noise suspicion.
Weights are proposed starting values and are renormalised over whichever
agents are enabled (this is what makes the ablation study possible).

Verdicts for candidate pixels:
  2  noise-suspected          high noise suspicion AND weak spatial support
  1  genuine change           G >= genuine_min and the agents agree
  3  uncertain / conflicting  the agents disagree, or G is in the middle band
  0  no change                weak evidence and no disagreement
Pixels outside the candidate set are 0 (no change).

G is an evidence support score, NOT a calibrated probability.
"""
import numpy as np

from data_engine.factor_analysis import FACTOR_NAMES, attribute_cause
from .base_agent import InvestigatorAgent

VERDICTS = {0: "no change", 1: "genuine change", 2: "noise-suspected", 3: "uncertain / conflicting"}


class DecisionAgent(InvestigatorAgent):
    name = "Decision Agent"
    emoji = "⚖️"
    role = "Weighs every piece of evidence, checks whether the agents agree, and gives a verdict or 'uncertain'."
    evidence_key = None
    stage = 3

    def investigate(self) -> dict:
        m = self.model
        ev = m.evidence
        cfg = self.cfg["decision"]
        weights = cfg["weights"]

        terms = []
        for key in ("spectral", "wavelet", "temporal", "spatial"):
            if ev.has(key):
                terms.append((key, weights[key], ev.get(key)))
        if ev.has("noise"):
            terms.append(("noise_inverse", weights["noise"], 1.0 - ev.get("noise")))
        if not terms:
            raise RuntimeError("Decision Agent received no evidence.")

        total_weight = sum(w for _, w, _ in terms)
        support = sum(w * v for _, w, v in terms) / total_weight
        stack = np.stack([v for _, _, v in terms])
        disagreement = stack.std(axis=0)
        agreement = 1.0 - np.clip(disagreement / 0.5, 0.0, 1.0)

        candidates = ev.extra("candidate", np.ones(m.shape, dtype=bool)) & m.valid

        noisy = np.zeros(m.shape, dtype=bool)
        if ev.has("noise"):
            noisy = ev.get("noise") >= cfg["noise_high"]
            if ev.has("spatial"):
                noisy &= ev.get("spatial") < cfg["strong_spatial"]

        disputed = disagreement > cfg["conflict_max"]
        genuine = (support >= cfg["genuine_min"]) & ~disputed
        uncertain = disputed | (support >= cfg["uncertain_min"])

        verdict = np.zeros(m.shape, dtype=np.uint8)
        verdict[candidates & noisy] = 2
        verdict[candidates & ~noisy & genuine] = 1
        verdict[candidates & ~noisy & ~genuine & uncertain] = 3

        support = np.where(m.valid, support, 0.0).astype(np.float32)
        ev.put_extra(self.name, "final_score", support, "genuine-change support score G")
        ev.put_extra(self.name, "classification", verdict, "verdict map (0-3)")
        ev.put_extra(self.name, "agreement", np.where(m.valid, agreement, 0.0).astype(np.float32),
                     "agreement between agents (1 = all agree)")

        # Kept only so explain_pixel() can replay this exact decision for one pixel.
        self._terms = terms
        self._total_weight = total_weight
        self._support = support
        self._disagreement = disagreement
        self._verdict = verdict
        self._candidates = candidates

        counts = {VERDICTS[c]: int(np.sum(verdict == c)) for c in VERDICTS}
        return {"evidence_used": [t[0] for t in terms], "verdict_counts": counts}

    # ------------------------------------------------------------------ explanation
    def explain_pixel(self, row: int, col: int, domain: str = "Agricultural Land") -> dict:
        """Symbolic, step-by-step account of the verdict at one pixel."""
        if not hasattr(self, "_verdict"):
            raise RuntimeError("Run the investigation before asking for a pixel explanation.")
        m, ev, cfg = self.model, self.model.evidence, self.cfg["decision"]
        h, w = m.shape
        row, col = int(row), int(col)
        if not (0 <= row < h and 0 <= col < w):
            raise IndexError(f"Pixel ({row}, {col}) is outside the {h} x {w} scene.")

        verdict_id = int(self._verdict[row, col])
        g = float(self._support[row, col])
        spread = float(self._disagreement[row, col])
        agreement = float(ev.extra("agreement")[row, col])

        breakdown = []
        for key, weight, values in self._terms:
            used = float(values[row, col])
            entry = {"evidence": key, "weight": round(weight / self._total_weight, 4),
                     "score": round(used, 4),
                     "contribution": round(weight * used / self._total_weight, 4)}
            if key == "noise_inverse":
                entry["evidence"] = "noise"
                entry["raw_noise_suspicion"] = round(1.0 - used, 4)
            breakdown.append(entry)

        factors = {name: round(float(ev.extra(name)[row, col]), 4)
                   for name in FACTOR_NAMES if ev.extra(name) is not None}
        s_score = float(ev.get("spectral")[row, col]) if ev.has("spectral") else 0.0
        if len(factors) == len(FACTOR_NAMES):
            attribution = attribute_cause(verdict_id, factors, s_score, domain)
        else:  # Spectral Agent benched: no factor maps to reason over
            attribution = {"real_change": "YES" if verdict_id == 1 else "NO", "causes": []}

        return {
            "pixel": (row, col),
            "verdict_id": verdict_id,
            "verdict_label": VERDICTS[verdict_id],
            "real_change": attribution["real_change"],
            "final_score": round(g, 4),
            "agreement": round(agreement, 4),
            "evidence_breakdown": breakdown,
            "spectral_factors": factors,
            "causes": attribution["causes"],
            "domain": domain,
            "explanation": self._explain_text(row, col, verdict_id, g, spread, cfg),
        }

    def _explain_text(self, row, col, verdict_id, g, spread, cfg) -> str:
        m, ev = self.model, self.model.evidence
        p = float(ev.get("spatial")[row, col]) if ev.has("spatial") else None
        n = float(ev.get("noise")[row, col]) if ev.has("noise") else None
        p_txt = f"spatial support P = {p:.2f}" if p is not None else "no spatial evidence (Spatial Agent benched)"

        if not m.valid[row, col]:
            return ("REAL CHANGE: NO. This pixel is invalid (non-finite or all-zero on one date), "
                    "so no agent examined it.")
        if verdict_id == 1:
            cluster = ("it sits inside a coherent connected change cluster"
                       if p is not None and p >= cfg["strong_spatial"] else "its spatial support is modest")
            return (f"REAL CHANGE: YES. Combined support G = {g:.2f} reaches the genuine-change threshold "
                    f"{cfg['genuine_min']:.2f}, and the agents agree (score spread {spread:.2f} <= "
                    f"{cfg['conflict_max']:.2f}). {p_txt[0].upper() + p_txt[1:]}: {cluster}.")
        if verdict_id == 2:
            return (f"REAL CHANGE: NO. Noise suspicion N = {n:.2f} reaches the noise threshold "
                    f"{cfg['noise_high']:.2f} while {p_txt} is below {cfg['strong_spatial']:.2f}: "
                    "the change is isolated or fine-scale, like a sensor or atmospheric disturbance.")
        if verdict_id == 3:
            if spread > cfg["conflict_max"]:
                why = (f"the agents disagree (score spread {spread:.2f} > {cfg['conflict_max']:.2f}), "
                       "so the system declines to force a verdict")
            else:
                why = (f"G = {g:.2f} lies in the uncertain band [{cfg['uncertain_min']:.2f}, "
                       f"{cfg['genuine_min']:.2f})")
            return f"REAL CHANGE: NO (uncertain). The pixel is a change candidate, but {why}."
        if not self._candidates[row, col]:
            return ("REAL CHANGE: NO. The pixel's change magnitude (CVA) stays below the candidate "
                    "threshold (scene mean + k standard deviations), so it was never a change candidate.")
        return (f"REAL CHANGE: NO. The pixel is a candidate, but combined support G = {g:.2f} is below "
                f"{cfg['uncertain_min']:.2f} and the agents do not disagree: the evidence is too weak.")
