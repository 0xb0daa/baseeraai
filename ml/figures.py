"""Create supplementary publication figures from the recorded experiment outputs."""

import json
from collections import Counter

import matplotlib
import numpy as np

from ml.data import RESULTS
from shared.features import EXTENDED, MINIMAL, required

matplotlib.use("Agg")
from matplotlib import pyplot as plt


def main():
    data = json.loads((RESULTS / "experiments.json").read_text(encoding="utf-8"))
    runs = [
        r
        for r in data["tuning"]
        if r.get("selector") == "l1" and r["algorithm"] == "logistic" and r["C"] == 0.08
    ]
    fig, axes = plt.subplots(len(runs), 2, figsize=(14, 5 * len(runs)), layout="constrained")
    for row, run in zip(np.atleast_2d(axes), runs, strict=True):
        frequencies = Counter(name for fold in run["selected_by_fold"] for name in fold)
        names, counts = zip(*frequencies.most_common(12), strict=True)
        row[0].barh(names[::-1], counts[::-1])
        row[0].set(
            title=f"{run['country']} | L1 selection stability (C=0.08)", xlabel="Selected folds"
        )
        coefficients = run["lasso_by_fold"]
        values = [np.median([fold[name] for fold in coefficients]) for name in names]
        row[1].barh(
            names[::-1],
            values[::-1],
            color=["#13796F" if v < 0 else "#AB482E" for v in values[::-1]],
        )
        row[1].set(title="Median standardized coefficient", xlabel="Logistic model coefficient")
    fig.savefig(RESULTS / "lasso_stability.png", dpi=220)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(16, 5), layout="constrained")
    configurations = {"minimal": MINIMAL, "extended": EXTENDED}
    for algorithm, marker in zip(("logistic", "forest", "lightgbm"), ("o", "s", "^"), strict=True):
        rows = [
            r
            for r in data["candidates"]
            if r["algorithm"] == algorithm
            and r["country"] == "Poland"
            and r["configuration"] in configurations
        ]
        for ax, counting in zip(axes[:2], (len, lambda names: len(required(names))), strict=True):
            ax.scatter(
                [counting(configurations[r["configuration"]]) for r in rows],
                [r["cv_ap"] for r in rows],
                label=algorithm,
                marker=marker,
            )
    axes[0].set(xlabel="Ratio count", ylabel="Training CV average precision")
    axes[1].set(xlabel="Financial input count", ylabel="Training CV average precision")
    axes[0].legend()
    summary = [
        row
        for row in data["tuning"]
        if row["stage"] == "imbalance"
        and row["country"] == "Poland"
        and row["configuration"] == "minimal"
    ]
    positions = range(1, len(summary) + 1)
    axes[2].boxplot([row["fold_ap"] for row in summary], positions=list(positions))
    axes[2].set_xticks(
        list(positions), [f"{r['algorithm']} / {r['strategy']}" for r in summary], rotation=65
    )
    axes[2].set(ylabel="Training CV average precision", title="Imbalance strategy comparison")
    fig.savefig(RESULTS / "selection_tradeoffs.png", dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    main()
