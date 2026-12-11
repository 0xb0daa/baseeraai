"""Dataset discovery, immutable file identities and canonical projections."""

import argparse
import hashlib
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from shared.features import FIELDS, RATIOS

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "ml/results"
POLISH = "https://doi.org/10.24432/C5F600"
TAIWAN = "https://archive.ics.uci.edu/dataset/572/taiwanese+bankruptcy+prediction"


@dataclass(frozen=True)
class Source:
    path: Path
    country: str
    horizon: int | None
    target: str
    provenance: str


def discover(directory: Path | None = None) -> list[Source]:
    directory = directory or Path(os.getenv("SME_DATASET_DIR", ROOT / "Dataset"))
    if not directory.is_dir() and not os.getenv("SME_DATASET_DIR"):
        directory = ROOT / "datasets"
    sources = [
        Source(path, "Poland", 6 - int(path.stem[-5]), "class", POLISH)
        for path in sorted(directory.glob("polish_bankruptcy_[1-5]year.csv"))
    ]
    sources.extend(
        Source(path, "Taiwan", None, "Bankrupt?", TAIWAN)
        for path in sorted(directory.glob("*taiwan*.csv"))
    )
    if not sources:
        raise FileNotFoundError(f"No supported CSV files found in {directory}")
    return sources


def load(source: Source) -> tuple[pd.DataFrame, pd.Series]:
    frame = pd.read_csv(source.path, na_values=["?"])
    frame.columns = frame.columns.str.strip()
    if frame.columns.has_duplicates:
        raise ValueError("Duplicate column labels")
    target = frame.pop(source.target)
    expected = 64 if source.country == "Poland" else 95
    if frame.shape[1] != expected or set(target.unique()) != {0, 1}:
        raise ValueError(f"Unexpected source schema in {source.path.name}")
    return frame.apply(pd.to_numeric, errors="raise"), target.astype(int)


def clean(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.replace([np.inf, -np.inf], np.nan)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )


def compatibility() -> list[dict]:
    return [
        {
            "feature": feature,
            **asdict(ratio),
            "formula": f"({' - '.join(ratio.numerator)}) / {ratio.denominator}",
            "inputs": sorted(ratio.fields),
            "statement_sections": sorted({FIELDS[field] for field in ratio.fields}),
            "interpretation": ratio.label,
            "units": "dimensionless ratio",
            "scaling": "Polish raw ratio where mapped; Taiwanese released scaling not invertible from supplied documentation",
            "classification": "unknown"
            if ratio.taiwan is None
            else "incompatible"
            if feature == "interest_coverage"
            else "approximate equivalent",
            "evidence": [POLISH, TAIWAN, "https://doi.org/10.1016/j.ejor.2016.01.012"],
            "limitations": "No verified Taiwanese inverse transform or equivalent outcome window.",
        }
        for feature, ratio in RATIOS.items()
    ]


def audit(directory: Path | None, output: Path) -> None:
    sns.set_theme(style="whitegrid")
    inventory = []
    output.mkdir(parents=True, exist_ok=True)
    cleaned = output / "cleaned"
    cleaned.mkdir(exist_ok=True)
    for source in discover(directory):
        raw, y = load(source)
        frame = clean(raw)
        target_corr = frame.corrwith(y).abs()
        quantiles = frame.quantile([0.25, 0.75])
        iqr = quantiles.loc[0.75] - quantiles.loc[0.25]
        outliers = frame.lt(quantiles.loc[0.25] - 1.5 * iqr) | frame.gt(
            quantiles.loc[0.75] + 1.5 * iqr
        )
        counts = y.value_counts().sort_index()
        groups = pd.util.hash_pandas_object(frame, index=False)
        meta = {
            **asdict(source),
            "path": source.path.name,
            "sha256": hashlib.sha256(source.path.read_bytes()).hexdigest(),
            "rows": len(frame),
            "predictors": len(frame.columns),
            "positive": int(y.sum()),
            "class_counts": {str(k): int(v) for k, v in counts.items()},
            "duplicate_predictors": int(groups.duplicated().sum()),
            "conflicting_duplicate_groups": int(y.groupby(groups).nunique().gt(1).sum()),
            "identifiers": None,
            "sme_representation": "Unknown",
            "scaling": "Raw ratio/days/amount mix"
            if source.country == "Poland"
            else "Mixed numeric ranges; original transform parameters unavailable",
            "missing_by_feature": frame.isna().sum().to_dict(),
            "infinite_by_feature": raw.abs().eq(np.inf).sum().to_dict(),
            "constant": frame.columns[frame.nunique() <= 1].tolist(),
            "near_constant": [
                c for c in frame if frame[c].value_counts(normalize=True).head(1).sum() > 0.995
            ],
            "dtype": frame.dtypes.astype(str).to_dict(),
            "outliers_iqr": outliers.sum().to_dict(),
            "negative_values": frame.lt(0).sum().to_dict(),
            "strong_target_associations": target_corr[target_corr >= 0.6].to_dict(),
        }
        if source.country == "Poland":
            discrepancy = (
                frame["equity_to_total_assets"] + frame["total_liabilities_to_total_assets"] - 1
            )
            meta["equity_plus_liabilities_ratio_deviation_gt_0_02"] = int(
                discrepancy.abs().gt(0.02).sum()
            )
        inventory.append(meta)
        frame.assign(target=y, source=source.path.stem).to_csv(
            cleaned / source.path.name, index=False
        )
        if source.country == "Poland":
            columns = {r.polish: name for name, r in RATIOS.items() if r.polish}
            frame[list(columns)].rename(columns=columns).assign(
                target=y, source=source.path.stem
            ).to_csv(cleaned / f"{source.path.stem}_canonical.csv", index=False)
        fig, axes = plt.subplots(2, 3, figsize=(16, 9), layout="constrained")
        fig.suptitle(source.path.stem)
        counts.rename(index={0: "Survived", 1: "Bankrupt"}).plot.bar(
            ax=axes[0, 0], title="Outcome count"
        )
        frame.isna().sum().nlargest(8).sort_values().plot.barh(
            ax=axes[0, 1], title="Missing values"
        )
        outliers.sum().nlargest(8).sort_values().plot.barh(ax=axes[0, 2], title="IQR flags")
        columns = target_corr.nlargest(8).index
        if len(columns):
            col = columns[0]
            lo, hi = frame[col].quantile([0.01, 0.99])
            axes[1, 0].hist(frame[col].clip(lo, hi).dropna(), bins=30)
            axes[1, 0].set_title(f"{col[:35]} (1st–99th percentile display)")
            sns.heatmap(
                frame[columns].corr(method="spearman"),
                ax=axes[1, 1],
                cmap="vlag",
                center=0,
                xticklabels=False,
                yticklabels=False,
            )
            axes[1, 1].set_title("Spearman correlation · 8 strongest target correlations")
        axes[1, 2].axis("off")
        plt.savefig(output / f"{source.path.stem}.png", dpi=180)
        plt.close(fig)
        frame.describe().T.to_csv(output / f"{source.path.stem}_summary.csv")
    write_json(output / "dataset_inventory.json", inventory)
    write_json(output / "compatibility.json", compatibility())
    pd.DataFrame(inventory)[
        ["path", "country", "horizon", "rows", "predictors", "positive", "duplicate_predictors"]
    ].to_csv(output / "dataset_comparison.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datasets", type=Path)
    parser.add_argument("--output", type=Path, default=RESULTS)
    args = parser.parse_args()
    audit(args.datasets, args.output)
