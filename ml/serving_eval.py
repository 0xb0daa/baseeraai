"""Measure holdout coverage for rows with all deployed ratios present."""

import json

import numpy as np
import pandas as pd

from backend.inference import registry
from ml.data import RESULTS, clean, discover, load, write_json
from ml.train import apply_calibration, metrics
from shared.features import RATIOS


def main():
    _, model = next(iter(registry(RESULTS.parent / "artifacts").values()))
    source = next(s for s in discover() if s.path.name == model["dataset"])
    raw, label = load(source)
    split = json.loads((RESULTS / "split_Poland.json").read_text(encoding="utf-8"))
    rows = split["rows"]["test"]
    columns = model["features"]
    data = clean(raw).loc[rows, [RATIOS[name].polish for name in columns]]
    data.columns = pd.Index(columns)
    complete = data.notna().all(axis=1)
    test = data.loc[complete]
    p = model["model"].predict_proba(test)[:, 1]
    if model["calibrator"] is not None:
        p = apply_calibration(model["calibrator"], p)
    write_json(
        RESULTS / "complete_ratio_holdout.json",
        {
            "model": model["version"],
            "holdout_rows": len(rows),
            "eligible_rows": len(test),
            "eligible_bankruptcies": int(label.loc[test.index].sum()),
            "coverage": float(np.mean(complete)),
            "criteria": "All deployed financial ratios present in the published ratios. "
            "Raw accounts and accounting checks are unobservable.",
            "metrics": metrics(label.loc[test.index], p, model["threshold"]),
        },
    )


if __name__ == "__main__":
    main()
