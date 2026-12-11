import json

import numpy as np
import pandas as pd
import pytest

from backend.inference import registry
from ml.data import compatibility, discover, load
from ml.train import aligned, pipeline, split
from shared.features import MINIMAL, RATIOS
from shared.model import explain


def test_sources_and_horizons():
    sources = discover()
    assert len(sources) == 6
    assert {row.horizon for row in sources if row.country == "Poland"} == set(range(1, 6))
    for source in sources:
        x, y = load(source)
        assert len(x) == len(y)
        assert set(y) == {0, 1}
    one_year = next(row for row in sources if row.horizon == 1)
    frame, y = load(one_year)
    assert frame.shape == (5910, 64)
    assert y.sum() == 410
    assert {row["feature"] for row in compatibility()} == RATIOS.keys()
    assert not any(
        row["classification"] in {"exact equivalent", "reliably convertible"}
        for row in compatibility()
    )


def test_split_groups_and_preprocessing_are_isolated():
    frame, y, _ = aligned(next(row for row in discover() if row.horizon == 1))
    names = [RATIOS[feature].polish for feature in MINIMAL]
    subset = frame[names]
    a, groups = split(frame, y, subset)
    b, _ = split(frame, y, subset)
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])
        for other in a.keys() - {key}:
            assert set(groups.iloc[a[key]]).isdisjoint(groups.iloc[a[other]])
    x = subset.iloc[a["train"]]
    y_train = y.iloc[a["train"]]
    model = pipeline("logistic", "oversample").fit(x, y_train)
    np.testing.assert_allclose(model.named_steps["impute"].statistics_, x.median())
    lasso = pipeline("logistic", "plain", selector="l1").fit(x, y_train)
    assert lasso.named_steps["select"].get_support().any()


def test_packaged_explanation_adds_to_base_output():
    items = registry("ml/artifacts")
    assert items
    _, artifact = next(iter(items.values()))
    frame = pd.DataFrame(
        [
            {
                "current_ratio": 1.8,
                "working_capital_ratio": 0.21,
                "liabilities_assets": 0.49,
                "roa": 0.056,
                "quick_ratio": 1.6,
                "ebit_assets": 0.075,
                "asset_turnover": 1.45,
            }
        ]
    )[artifact["features"]]
    prediction = artifact["model"].predict_proba(frame)[0, 1]
    shap, names = explain(artifact, frame)
    assert names == artifact["features"]
    estimate = float(shap.base_values[0] + shap.values[0].sum())
    if artifact["algorithm"] == "forest":
        assert estimate == pytest.approx(prediction, abs=1e-5)
    else:
        from scipy.special import expit

        assert expit(estimate) == pytest.approx(prediction, abs=1e-5)
    assert json.loads(json.dumps(artifact["metrics"])) == artifact["metrics"]


def test_required_ratios_preserve_signed_equity_and_zero_denominators():
    assert RATIOS["equity_ratio"].compute({"equity": -10, "total_assets": 100}) == -0.1
    assert RATIOS["current_ratio"].compute({"current_assets": 0, "current_liabilities": 10}) == 0
    assert RATIOS["current_ratio"].compute({"current_assets": 50, "current_liabilities": 0}) is None
    assert RATIOS["roa"].compute({"total_assets": 100}) is None
