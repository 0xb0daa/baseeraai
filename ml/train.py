"""Reproducible within-source experiments and production artifact export."""

import argparse
import hashlib
import re
from pathlib import Path

import joblib
import numpy as np
import optuna
import pandas as pd
from imblearn.over_sampling import RandomOverSampler
from imblearn.pipeline import Pipeline
from lightgbm import LGBMClassifier
from matplotlib import pyplot as plt
from scipy.special import logit
from sklearn.calibration import calibration_curve
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import SelectFromModel, SelectKBest, mutual_info_classif
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    auc,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    fbeta_score,
    matthews_corrcoef,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedGroupKFold, cross_validate
from sklearn.preprocessing import RobustScaler

from ml.data import RESULTS, clean, discover, load, write_json
from shared.features import ALTMAN, EXTENDED, LIMITATIONS, MINIMAL, RATIOS, VERSION, required
from shared.model import explain
from shared.preprocessing import CorrelationFilter, QuantileClip

SEED = 1947
ALGOS = ("logistic", "forest", "lightgbm")
STRATEGIES = ("plain", "weighted", "oversample")


def split(frame, target, grouping):
    groups = pd.util.hash_pandas_object(grouping, index=False)
    outer = StratifiedGroupKFold(10, shuffle=True, random_state=SEED)
    blocks = [test for _, test in outer.split(frame, target, groups)]
    return {
        "train": np.concatenate(blocks[:6]),
        "calibration": blocks[6],
        "threshold": blocks[7],
        "test": np.concatenate(blocks[8:]),
    }, groups


def aligned(source):
    frame, target = load(source)
    frame = clean(frame)
    fingerprint = pd.util.hash_pandas_object(frame, index=False)
    conflicts = target.groupby(fingerprint).transform("nunique") > 1
    keep = ~conflicts & ~fingerprint.duplicated()
    return (
        frame.loc[keep],
        target.loc[keep],
        {
            "conflicting_rows_excluded": int(conflicts.sum()),
            "same_label_duplicates_excluded": int((~conflicts & fingerprint.duplicated()).sum()),
        },
    )


def pipeline(algo, strategy, params=None, selector=None):
    params = params or {}
    weight = "balanced" if strategy == "weighted" else None
    steps = []
    if algo != "lightgbm" or strategy == "oversample" or selector:
        steps.append(("impute", SimpleImputer(strategy="median", keep_empty_features=True)))
    if algo == "logistic" or selector == "l1":
        steps.append(("clip", QuantileClip()))
        steps.append(("scale", RobustScaler(quantile_range=(5, 95), unit_variance=True)))
    if selector == "l1":
        steps.append(
            (
                "select",
                SelectFromModel(
                    LogisticRegression(
                        penalty="l1",
                        C=params.get("selection_c", 0.08),
                        solver="liblinear",
                        class_weight="balanced",
                        max_iter=1000,
                        random_state=SEED,
                    ),
                    threshold=1e-7,
                ),
            )
        )
    if selector == "correlation":
        steps.append(("select", CorrelationFilter()))
    if selector == "mi":
        from functools import partial

        steps.append(("select", SelectKBest(partial(mutual_info_classif, random_state=SEED), k=12)))
    if strategy == "oversample":
        steps.append(("sample", RandomOverSampler(sampling_strategy=0.5, random_state=SEED)))
    if algo == "logistic":
        penalty = params.get("penalty", "l2")
        model = LogisticRegression(
            solver="saga" if penalty == "elasticnet" else "liblinear",
            penalty=penalty,
            l1_ratio=0.5 if penalty == "elasticnet" else None,
            C=params.get("C", 0.3),
            class_weight=weight,
            max_iter=1500,
            random_state=SEED,
        )
    elif algo == "forest":
        model = RandomForestClassifier(
            n_estimators=params.get("n_estimators", 100),
            max_depth=params.get("max_depth", 10),
            min_samples_leaf=params.get("leaf", 5),
            min_samples_split=params.get("split", 8),
            max_features=params.get("features", "sqrt"),
            class_weight=weight,
            n_jobs=2,
            random_state=SEED,
        )
    else:
        model = LGBMClassifier(
            n_estimators=params.get("n_estimators", 120),
            learning_rate=params.get("lr", 0.04),
            num_leaves=params.get("leaves", 15),
            max_depth=params.get("max_depth", 6),
            min_child_samples=params.get("leaf", 25),
            colsample_bytree=params.get("columns", 0.85),
            subsample=params.get("rows", 0.85),
            subsample_freq=1,
            reg_alpha=params.get("alpha", 0.1),
            reg_lambda=params.get("lambda", 1.0),
            class_weight=weight,
            random_state=SEED,
            verbosity=-1,
            n_jobs=2,
            deterministic=True,
            force_col_wise=True,
        )
    return Pipeline([*steps, ("model", model)])


def parameters(trial, algo):
    if algo == "logistic":
        return {
            "C": trial.suggest_float("C", 0.003, 2, log=True),
            "penalty": trial.suggest_categorical("penalty", ["l1", "l2", "elasticnet"]),
        }
    if algo == "forest":
        return {
            "n_estimators": trial.suggest_int("n_estimators", 70, 160),
            "max_depth": trial.suggest_int("max_depth", 4, 18),
            "leaf": trial.suggest_int("leaf", 2, 16),
            "split": trial.suggest_int("split", 4, 20),
            "features": trial.suggest_categorical("features", ["sqrt", 0.7]),
        }
    return {
        "n_estimators": trial.suggest_int("n_estimators", 70, 200),
        "max_depth": trial.suggest_int("max_depth", 3, 8),
        "lr": trial.suggest_float("lr", 0.015, 0.12, log=True),
        "leaves": trial.suggest_int("leaves", 7, 28),
        "leaf": trial.suggest_int("leaf", 14, 55),
        "columns": trial.suggest_float("columns", 0.7, 1),
        "rows": trial.suggest_float("rows", 0.75, 1),
        "alpha": trial.suggest_float("alpha", 0.01, 1, log=True),
        "lambda": trial.suggest_float("lambda", 0.1, 5, log=True),
    }


def calibrate(raw, y, name):
    scores = logit(np.clip(raw, 1e-7, 1 - 1e-7))
    if name == "sigmoid":
        return LogisticRegression(C=100).fit(scores.reshape(-1, 1), y)
    return IsotonicRegression(out_of_bounds="clip").fit(scores, y)


def apply_calibration(estimator, scores):
    scores = logit(np.clip(scores, 1e-7, 1 - 1e-7))
    if hasattr(estimator, "predict_proba"):
        return estimator.predict_proba(scores.reshape(-1, 1))[:, 1]
    return estimator.predict(scores)


def metrics(y, scores, threshold):
    pred = scores >= threshold
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    p, r, _ = precision_recall_curve(y, scores)
    return {
        "accuracy": accuracy_score(y, pred),
        "balanced_accuracy": balanced_accuracy_score(y, pred),
        "precision": precision_score(y, pred, zero_division=0),
        "recall": recall_score(y, pred),
        "specificity": float(tn / (tn + fp)),
        "f1": f1_score(y, pred),
        "f2": fbeta_score(y, pred, beta=2),
        "roc_auc": roc_auc_score(y, scores),
        "average_precision": average_precision_score(y, scores),
        "pr_auc_trapezoidal": auc(r, p),
        "mcc": matthews_corrcoef(y, pred),
        "brier": brier_score_loss(y, scores),
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
        "prevalence": float(np.mean(y)),
    }


def curves(y, p):
    fpr, tpr, _ = roc_curve(y, p)
    precision, recall, _ = precision_recall_curve(y, p)
    fraction, mean = calibration_curve(y, p, n_bins=8, strategy="quantile")
    return {
        "roc": list(zip(fpr.tolist(), tpr.tolist(), strict=False)),
        "pr": list(zip(recall.tolist(), precision.tolist(), strict=False)),
        "calibration": list(zip(mean.tolist(), fraction.tolist(), strict=False)),
    }


def ci_ap(y, p, draws=400):
    rng = np.random.default_rng(SEED)
    y = np.asarray(y)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    results = []
    for _ in range(draws):
        ids = np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
        results.append(average_precision_score(y[ids], p[ids]))
    return np.quantile(results, [0.025, 0.975]).tolist()


def run_case(source, trials, output):
    raw, y, exclusions = aligned(source)
    canonical = pd.DataFrame(
        {name: raw[RATIOS[name].polish] for name in EXTENDED if RATIOS[name].polish in raw}
    )
    if not canonical.empty:
        grouping = canonical[list(MINIMAL)]
    else:
        grouping = raw
    partitions, groups = split(raw, y, grouping)
    train, cal, tune, test = (
        partitions[name] for name in ("train", "calibration", "threshold", "test")
    )
    holdout = y.iloc[test]
    write_json(
        output / f"split_{source.country}.json",
        {
            "seed": SEED,
            "source": source.path.name,
            "sha256": hashlib.sha256(source.path.read_bytes()).hexdigest(),
            "rows": {k: raw.index[v].tolist() for k, v in partitions.items()},
            "prevalence": {k: float(y.iloc[v].mean()) for k, v in partitions.items()},
            **exclusions,
        },
    )
    candidates = []
    tuning = []
    cv = list(
        StratifiedGroupKFold(3, shuffle=True, random_state=SEED).split(
            raw.iloc[train], y.iloc[train], groups.iloc[train]
        )
    )
    # Retain raw extremes. The constant audit flag and ambiguous status flag are
    # excluded from the Taiwanese reference configuration by field definition.
    full = raw.drop(columns=["Liability-Assets Flag", "Net Income Flag"], errors="ignore")
    configurations = {"full": full}
    if not canonical.empty:
        configurations |= {"minimal": canonical[list(MINIMAL)], "extended": canonical}
    for config, x in configurations.items():
        print(source.country, config, flush=True)
        for algo in ALGOS:

            def evaluate(estimator, fitted=False, x=x):
                return cross_validate(
                    estimator,
                    x.iloc[train],
                    y.iloc[train],
                    cv=cv,
                    scoring="average_precision",
                    return_estimator=fitted,
                    error_score="raise",
                )

            baselines = {}
            for strategy in STRATEGIES:
                scores = evaluate(pipeline(algo, strategy))["test_score"]
                baselines[strategy] = float(scores.mean())
                tuning.append(
                    {
                        "configuration": config,
                        "algorithm": algo,
                        "strategy": strategy,
                        "stage": "imbalance",
                        "fold_ap": scores.tolist(),
                    }
                )
            study = optuna.create_study(
                direction="maximize", sampler=optuna.samplers.TPESampler(seed=SEED)
            )

            def objective(trial, algo=algo):
                strategy = trial.suggest_categorical("strategy", list(STRATEGIES))
                params = parameters(trial, algo)
                values = evaluate(pipeline(algo, strategy, params))["test_score"]
                trial.set_user_attr("fold_ap", values.tolist())
                return float(values.mean())

            study.enqueue_trial({"strategy": max(baselines, key=baselines.get)})
            study.optimize(objective, n_trials=trials)
            for trial in study.trials:
                tuning.append(
                    {
                        "configuration": config,
                        "algorithm": algo,
                        "stage": "search",
                        "parameters": trial.params,
                        "fold_ap": trial.user_attrs["fold_ap"],
                    }
                )
            params = dict(study.best_params)
            strategy = params.pop("strategy")
            options = [(study.best_value, None, params)]
            if config == "full":
                for selector, c in (
                    ("l1", 0.02),
                    ("l1", 0.08),
                    ("l1", 0.3),
                    ("mi", None),
                    ("correlation", None),
                ):
                    sel_params = params | {"selection_c": c}
                    cv_result = evaluate(pipeline(algo, strategy, sel_params, selector), True)
                    selected = [
                        x.columns[est.named_steps["select"].get_support()].tolist()
                        for est in cv_result["estimator"]
                    ]
                    lasso = (
                        [
                            dict(
                                zip(
                                    x.columns,
                                    est.named_steps["select"].estimator_.coef_[0].tolist(),
                                    strict=False,
                                )
                            )
                            for est in cv_result["estimator"]
                        ]
                        if selector == "l1"
                        else []
                    )
                    values = cv_result["test_score"]
                    tuning.append(
                        {
                            "configuration": config,
                            "algorithm": algo,
                            "stage": "selection",
                            "selector": selector,
                            "C": c,
                            "selected_by_fold": selected,
                            "lasso_by_fold": lasso,
                            "fold_ap": values.tolist(),
                        }
                    )
                    options.append((float(values.mean()), selector, sel_params))
            cv_ap, selector, params = max(options, key=lambda item: item[0])
            model = pipeline(algo, strategy, params, selector).fit(x.iloc[train], y.iloc[train])
            calibration_scores = model.predict_proba(x.iloc[cal])[:, 1]
            validation_scores = model.predict_proba(x.iloc[tune])[:, 1]
            choices = {
                n: calibrate(calibration_scores, y.iloc[cal], n) for n in ("sigmoid", "isotonic")
            }
            briers = {
                n: brier_score_loss(y.iloc[tune], apply_calibration(e, validation_scores))
                for n, e in choices.items()
            }
            briers["raw"] = brier_score_loss(y.iloc[tune], validation_scores)
            calibration_name = min(briers, key=briers.get)
            calibration = choices.get(calibration_name)
            scores = (
                validation_scores
                if calibration is None
                else apply_calibration(calibration, validation_scores)
            )
            thresholds = [
                (float(t), float(fbeta_score(y.iloc[tune], scores >= t, beta=2)))
                for t in np.unique(scores)
            ]
            threshold = max(thresholds, key=lambda row: (row[1], row[0]))[0]
            candidates.append(
                {
                    "configuration": config,
                    "algorithm": algo,
                    "strategy": strategy,
                    "selector": selector,
                    "parameters": params,
                    "cv_ap": cv_ap,
                    "validation_ap": average_precision_score(y.iloc[tune], scores),
                    "validation_brier": briers,
                    "calibration": calibration_name,
                    "threshold": threshold,
                    "threshold_curve": thresholds,
                    "_model": model,
                    "_frame": x,
                    "_calibrator": calibration,
                }
            )
    eligible = [c for c in candidates if c["configuration"] != "full"]
    # Predeclared 0.01 AP tolerance makes a simpler statement form preferable when discrimination
    # is nearly tied. No holdout labels have been used to reach this decision.
    best = max((c["cv_ap"] for c in eligible), default=0)
    winner = (
        min(
            (c for c in eligible if c["cv_ap"] >= best - 0.01),
            key=lambda c: (
                len(required(c["_frame"].columns.tolist())),
                -c["cv_ap"],
                min(c["validation_brier"].values()),
            ),
        )
        if eligible
        else None
    )
    dummy = DummyClassifier(strategy="prior").fit(raw.iloc[train], y.iloc[train])
    dummy_p = dummy.predict_proba(raw.iloc[test])[:, 1]
    records = [
        {"configuration": "full", "algorithm": "dummy", "test": metrics(holdout, dummy_p, 0.5)}
    ]
    artifact = None
    for candidate in candidates:
        model, frame, calibrator = (candidate.pop(k) for k in ("_model", "_frame", "_calibrator"))
        raw_test_p = model.predict_proba(frame.iloc[test])[:, 1]
        p = raw_test_p if calibrator is None else apply_calibration(calibrator, raw_test_p)
        candidate.update(
            test=metrics(holdout, p, candidate["threshold"]),
            curves=curves(holdout, p),
            raw_test_brier=brier_score_loss(holdout, raw_test_p),
            selected=candidate is winner,
        )
        if candidate is winner:
            names = frame.columns.tolist()
            version = f"pl-1y-{candidate['algorithm']}-{VERSION}-{hashlib.sha256(source.path.read_bytes()).hexdigest()[:8]}"
            bounds = frame.iloc[train].quantile([0.005, 0.995]).to_dict()
            artifact = {
                "version": version,
                "schema_version": VERSION,
                "algorithm": candidate["algorithm"],
                "dataset": source.path.name,
                "features": names,
                "horizon": 1,
                "target": "Bankruptcy within one year",
                "limitations": LIMITATIONS,
                "threshold": candidate["threshold"],
                "calibration": candidate["calibration"],
                "metrics": candidate["test"],
                "model": model,
                "calibrator": calibrator,
                "background": frame.iloc[train].dropna().sample(96, random_state=SEED),
                "bounds": {name: list(bounds[name].values()) for name in names},
                "feature_spec": {name: repr(RATIOS[name]) for name in names},
            }
            candidate["average_precision_ci95_stratified"] = ci_ap(holdout, p)
            selected = frame.iloc[test].sample(220, random_state=SEED)
            explanation, columns = explain(artifact, selected)
            importance = np.abs(explanation.values).mean(axis=0)
            candidate["global_shap"] = dict(zip(columns, importance.tolist(), strict=False))
            perm = permutation_importance(
                model,
                frame.iloc[test],
                holdout,
                scoring="average_precision",
                n_repeats=5,
                random_state=SEED,
            )
            candidate["permutation_importance"] = dict(
                zip(names, perm.importances_mean.tolist(), strict=False)
            )
            tree_importance = getattr(model.named_steps["model"], "feature_importances_", None)
            if tree_importance is not None:
                candidate["tree_importance"] = dict(
                    zip(names, tree_importance.tolist(), strict=False)
                )
            import shap

            shap.plots.beeswarm(explanation, show=False)
            plt.savefig(output / "global_shap.png", dpi=220, bbox_inches="tight")
            plt.close()
            top = int(np.argmax(importance))
            plt.scatter(selected.iloc[:, top], explanation.values[:, top], alpha=0.5, s=10)
            plt.xlabel(names[top])
            plt.ylabel("SHAP contribution")
            plt.xscale("symlog")
            plt.savefig(output / "shap_dependence.png", dpi=220, bbox_inches="tight")
            plt.close()
            alt = sum(
                weight * raw.iloc[test][RATIOS[name].polish] for name, weight in ALTMAN.items()
            )
            mask = alt.notna().to_numpy()
            eligible_y = holdout.iloc[mask]
            candidate["altman_comparison"] = {
                "eligible": int(mask.sum()),
                "altman": {
                    "roc_auc": roc_auc_score(eligible_y, -alt.to_numpy()[mask]),
                    "average_precision": average_precision_score(eligible_y, -alt.to_numpy()[mask]),
                    "confusion_matrix": confusion_matrix(
                        eligible_y, alt.to_numpy()[mask] < 1.1
                    ).tolist(),
                },
                "machine_learning": metrics(eligible_y, p[mask], candidate["threshold"]),
            }
        records.append(candidate)
    return records, tuning, artifact


def plot_results(records, output):
    fig, axes = plt.subplots(2, 3, figsize=(16, 9), layout="constrained")
    for axis, kind, labels in zip(
        axes.flat,
        ("roc", "pr", "calibration"),
        (
            ("False positive rate", "True positive rate"),
            ("Recall", "Precision"),
            ("Expected score", "Observed fraction"),
        ),
        strict=False,
    ):
        for record in records:
            if record.get("configuration") not in ("full", "minimal") or "curves" not in record:
                continue
            points = record["curves"][kind]
            axis.plot(
                *zip(*points, strict=False),
                label=f"{record['country']} {record['algorithm']} {record['configuration']}",
            )
        axis.set(xlabel=labels[0], ylabel=labels[1], title=kind.upper())
    axes[0, 0].legend(fontsize=6, loc="lower right")
    winner = next(r for r in records if r.get("selected"))
    matrix = winner["test"]["confusion_matrix"]
    axes[1, 0].imshow(matrix, cmap="Blues")
    for i, row in enumerate(matrix):
        for j, number in enumerate(row):
            axes[1, 0].text(j, i, str(number), ha="center", va="center")
    axes[1, 0].set(xlabel="Predicted", ylabel="Observed", title="Selected model confusion matrix")
    axes[1, 1].plot(*zip(*winner["threshold_curve"], strict=False))
    axes[1, 1].set(xlabel="Threshold", ylabel="F2", title="Validation threshold selection")
    shap_values = winner["global_shap"]
    axes[1, 2].barh(list(shap_values), list(shap_values.values()))
    axes[1, 2].set(title="Mean absolute SHAP contribution")
    fig.savefig(output / "experiment_curves.png", dpi=220)
    plt.close(fig)


def main(args):
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    args.output.mkdir(parents=True, exist_ok=True)
    records, tuning = [], []
    sources = [
        source
        for source in discover(args.datasets)
        if source.country == "Taiwan" or source.horizon == 1
    ]
    if sorted(source.country for source in sources) != ["Poland", "Taiwan"]:
        raise ValueError("Provide one Polish one-year file and one Taiwanese file.")
    if args.release and not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,24}", args.release):
        raise ValueError("Release suffix must contain 1–25 lowercase letters, digits or hyphens.")
    if args.trials < 1:
        raise ValueError("Use at least one tuning trial per algorithm.")
    for source in sources:
        rows, search, artifact = run_case(source, args.trials, args.output)
        records.extend({"country": source.country, **r} for r in rows)
        tuning.extend({"country": source.country, **r} for r in search)
        if artifact:
            if args.release:
                artifact["version"] += "-" + args.release
            args.artifact.parent.mkdir(parents=True, exist_ok=True)
            temporary = args.artifact.with_suffix(".pending")
            joblib.dump(artifact, temporary, compress=3)
            temporary.replace(args.artifact)
            manifest = {
                k: v for k, v in artifact.items() if k not in ("model", "calibrator", "background")
            }
            manifest["sha256"] = hashlib.sha256(args.artifact.read_bytes()).hexdigest()
            write_json(args.artifact.with_suffix(".json"), manifest)
    comparison = {
        "experiments": {
            "E01": "Executed",
            "E02": "Executed",
            **{
                f"E{i:02}": "Infeasible: no verified common feature transform and outcome window."
                for i in range(3, 8)
            },
        },
        "candidates": records,
        "tuning": tuning,
        "limitations": LIMITATIONS,
    }
    write_json(args.output / "experiments.json", comparison)
    pd.DataFrame(
        [
            {**{k: row[k] for k in ("country", "algorithm", "configuration")}, **row["test"]}
            for row in records
        ]
    ).to_csv(args.output / "models.csv", index=False)
    plot_results(records, args.output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datasets", type=Path)
    parser.add_argument("--output", type=Path, default=RESULTS)
    parser.add_argument("--artifact", type=Path, default=RESULTS.parent / "artifacts/active.joblib")
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--release", default="", help="Version suffix for a new artifact release.")
    main(parser.parse_args())
