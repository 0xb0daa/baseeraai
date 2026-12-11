"""Training-only early-stopping sensitivity with independent outer folds."""

import json

import pandas as pd
from lightgbm import early_stopping
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.model_selection import StratifiedGroupKFold

from ml.data import RESULTS, clean, discover, load, write_json
from ml.train import SEED, pipeline
from shared.features import EXTENDED, MINIMAL, RATIOS


def evaluate_source(source):
    observed, target = load(source)
    split = json.loads((RESULTS / f"split_{source.country}.json").read_text(encoding="utf-8"))
    training_rows = split["rows"]["train"]
    frame, target = clean(observed).loc[training_rows], target.loc[training_rows]
    if source.country == "Poland":
        frame = pd.DataFrame({name: frame[RATIOS[name].polish] for name in EXTENDED})
        group_frame = frame[list(MINIMAL)]
    else:
        frame = frame.drop(columns=["Liability-Assets Flag", "Net Income Flag"], errors="ignore")
        group_frame = frame
    groups = pd.util.hash_pandas_object(group_frame, index=False)
    outer = StratifiedGroupKFold(3, shuffle=True, random_state=SEED)
    data = []
    for fold, (development, evaluation) in enumerate(outer.split(frame, target, groups), 1):
        inner = StratifiedGroupKFold(4, shuffle=True, random_state=SEED + fold)
        fit, stop = next(
            inner.split(frame.iloc[development], target.iloc[development], groups.iloc[development])
        )
        fit, stop = development[fit], development[stop]
        x_fit, y_fit = frame.iloc[fit], target.iloc[fit]
        x_evaluation, y_evaluation = frame.iloc[evaluation], target.iloc[evaluation]
        alternative = pipeline("lightgbm", "plain", {"n_estimators": 240})
        model = alternative.named_steps["model"]
        model.fit(
            x_fit,
            y_fit,
            eval_set=[(frame.iloc[stop], target.iloc[stop])],
            eval_metric="average_precision",
            callbacks=[early_stopping(25, verbose=False)],
        )
        fixed = pipeline("lightgbm", "plain").fit(x_fit, y_fit)
        for name, estimator, rounds in (
            ("early_stop", model, model.best_iteration_),
            ("fixed_120", fixed, 120),
        ):
            prediction = estimator.predict_proba(x_evaluation)[:, 1]
            data.append(
                {
                    "source": source.country,
                    "fold": fold,
                    "setting": name,
                    "iterations": rounds,
                    "average_precision": average_precision_score(y_evaluation, prediction),
                    "brier": brier_score_loss(y_evaluation, prediction),
                }
            )
    return data


def main():
    rows = [
        row
        for source in discover()
        if source.country == "Taiwan" or source.horizon == 1
        for row in evaluate_source(source)
    ]
    write_json(RESULTS / "early_stopping.json", rows)
    table = pd.DataFrame(rows)
    print(table.groupby(["source", "setting"])[["average_precision", "brier", "iterations"]].mean())


if __name__ == "__main__":
    main()
