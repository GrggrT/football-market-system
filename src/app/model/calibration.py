
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

import numpy as np


@dataclass
class CalibrationModel:
    """Simple Platt-style calibration wrapper."""

    slope: float
    intercept: float
    method: str = "platt"

    def apply(self, probability: float) -> float:
        """Apply calibration to a probability value."""
        eps = 1e-6
        prob = np.clip(probability, eps, 1 - eps)
        logit = np.log(prob / (1 - prob))
        calibrated = 1 / (1 + np.exp(-(self.slope * logit + self.intercept)))
        return float(np.clip(calibrated, eps, 1 - eps))

    @classmethod
    def fit_platt(cls, model_probs: Sequence[float], outcomes: Sequence[int]) -> "CalibrationModel":
        """Fit a Platt scaling model given model probabilities and binary outcomes."""
        eps = 1e-6
        probs = np.clip(np.asarray(model_probs, dtype=float), eps, 1 - eps)
        y = np.asarray(outcomes, dtype=float)
        logits = np.log(probs / (1 - probs))
        A = np.vstack([logits, np.ones_like(logits)]).T
        slope, intercept = np.linalg.lstsq(A, y, rcond=None)[0]
        return cls(float(slope), float(intercept))

    @classmethod
    def identity(cls) -> "CalibrationModel":
        """Return an identity calibration (no adjustment)."""
        return cls(1.0, 0.0, method="identity")

    def calibrate_series(self, probabilities: Iterable[float]) -> list[float]:
        """Apply the calibration to an iterable of probabilities."""
        return [self.apply(prob) for prob in probabilities]
