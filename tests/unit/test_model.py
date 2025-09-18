
from __future__ import annotations

import numpy as np

from app.model.calibration import CalibrationModel
from app.model.dixon_coles import DixonColesModel
from app.model.pricing import build_score_matrix, price_markets


def test_score_matrix_sums_to_one() -> None:
    model = DixonColesModel(league='EPL', lambda_home=1.4, lambda_away=1.2)
    matrix = build_score_matrix(model)
    assert np.isclose(matrix.sum(), 1.0)


def test_price_markets_probabilities() -> None:
    model = DixonColesModel(league='EPL', lambda_home=1.4, lambda_away=1.2)
    markets = price_markets(build_score_matrix(model))
    probs = markets['1x2']
    assert round(probs['H'] + probs['D'] + probs['A'], 4) == 1.0
    assert markets['totals']['O2.5'] + markets['totals']['U2.5'] == 1.0


def test_calibration_apply() -> None:
    model_probs = [0.4, 0.5, 0.6]
    outcomes = [0, 1, 1]
    calibration = CalibrationModel.fit_platt(model_probs, outcomes)
    calibrated = calibration.calibrate_series(model_probs)
    assert len(calibrated) == len(model_probs)
    assert all(0 < prob < 1 for prob in calibrated)
