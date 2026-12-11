"""Artifact-independent SHAP formulation for binary models."""

import numpy as np
import shap


def explain(artifact, frame):
    pipeline = artifact["model"]
    model = pipeline.named_steps["model"]
    background = artifact["background"]
    # Transform rows while bypassing training-only samplers.
    for name, step in pipeline.steps[:-1]:
        if name != "sample":
            background = step.transform(background)
            frame = step.transform(frame)
    names = artifact["features"]
    algo = artifact["algorithm"]
    if algo == "logistic":
        explainer = shap.LinearExplainer(model, background)
    else:
        explainer = shap.TreeExplainer(
            model,
            np.asarray(background),
            feature_perturbation="interventional",
            model_output="probability" if algo == "forest" else "raw",
        )
    values = explainer(frame)
    if values.values.ndim == 3:
        values = values[..., 1]
    values.feature_names = names
    return values, names
