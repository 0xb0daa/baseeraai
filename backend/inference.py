"""Trusted artifact registry and model inference."""

import hashlib
import json
import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.special import logit

from shared.features import RATIOS, VERSION, altman
from shared.model import explain


def registry(directory):
    items = {}
    for path in sorted(Path(directory).glob("*.joblib")):
        try:
            manifest = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
            with path.open("rb") as handle:
                if hashlib.file_digest(handle, "sha256").hexdigest() != manifest["sha256"]:
                    raise ValueError("Invalid model checksum")
                handle.seek(0)
                artifact = joblib.load(handle)
            manifest_keys = set(manifest) - {"sha256"}
            if any(artifact[key] != manifest[key] for key in manifest_keys):
                raise ValueError("Artifact metadata mismatch")
            if artifact["schema_version"] != VERSION or not artifact["features"]:
                raise ValueError("Incompatible feature schema")
            for feature in artifact["features"]:
                if artifact["feature_spec"][feature] != repr(RATIOS[feature]):
                    raise ValueError("Incompatible ratio definition")
            items[artifact["version"]] = (manifest, artifact)
        except Exception:
            logging.getLogger(__name__).exception("Model artifact rejected: %s", path.name)
    return items


def predict(artifact, validation, industry):
    ratios = validation["ratios"]
    features = artifact["features"]
    row = pd.DataFrame([[ratios[name] for name in features]], columns=features)
    raw = float(artifact["model"].predict_proba(row)[0, 1])
    calibrator = artifact["calibrator"]
    score = raw
    if calibrator is not None:
        transformed = logit(np.clip(raw, 1e-7, 1 - 1e-7))
        score = float(
            calibrator.predict_proba([[transformed]])[0, 1]
            if hasattr(calibrator, "predict_proba")
            else calibrator.predict([transformed])[0]
        )
    explanation, names = explain(artifact, row)
    contributions = [
        {
            "id": name,
            "label": RATIOS[name].label,
            "value": ratios[name],
            "contribution": float(amount),
            "direction": "higher" if amount > 0 else "lower" if amount < 0 else "neutral",
        }
        for name, amount in zip(names, explanation.values[0], strict=True)
    ]
    contributions.sort(key=lambda item: abs(item["contribution"]), reverse=True)
    warnings = list(validation["warnings"])
    for name in features:
        low, high = artifact["bounds"][name]
        if not low <= ratios[name] <= high:
            warnings.append(f"{RATIOS[name].label} is outside the central 99% of training values.")
    benchmark = altman(ratios)
    if any(word in industry.lower() for word in ("bank", "insur", "financial service")):
        benchmark = {
            "name": benchmark["name"],
            "status": "unavailable",
            "reason": "The benchmark is intended for nonfinancial firms.",
        }
        warnings.append("Model applicability to regulated financial institutions is unverified.")
    return {
        "score": score,
        "category": "higher" if score >= artifact["threshold"] else "lower",
        "calibrated_probability": None,
        "threshold": artifact["threshold"],
        "horizon_years": artifact["horizon"],
        "target": artifact["target"],
        "schema_version": artifact["schema_version"],
        "ratios": ratios,
        "warnings": warnings,
        "benchmark": benchmark,
        "limitations": artifact["limitations"],
        "explanation": {
            "baseline": float(explanation.base_values[0]),
            "output_space": "uncalibrated probability"
            if artifact["algorithm"] == "forest"
            else "uncalibrated log-odds",
            "contributions": contributions,
            "interpretation": "Contributions describe the model output relative to its training reference. "
            "They do not establish causation.",
        },
    }
