"""Training-fitted numerical preprocessing."""

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin


class QuantileClip(TransformerMixin, BaseEstimator):
    """Bound linear-model sensitivity to extreme ratios using training quantiles."""

    def fit(self, x, y=None):
        self.bounds_ = np.quantile(x, [0.005, 0.995], axis=0)
        return self

    def transform(self, x):
        return np.clip(x, *self.bounds_)


class CorrelationFilter(TransformerMixin, BaseEstimator):
    """Keep the earliest feature in a highly correlated group."""

    def __init__(self, threshold=0.95):
        self.threshold = threshold

    def fit(self, x, y=None):
        with np.errstate(invalid="ignore", divide="ignore"):
            corr = np.nan_to_num(np.abs(np.corrcoef(x, rowvar=False)))
        keep = []
        for index in range(x.shape[1]):
            if not np.any(corr[index, keep] >= self.threshold):
                keep.append(index)
        self.support_ = np.isin(np.arange(x.shape[1]), keep)
        return self

    def transform(self, x):
        return np.asarray(x)[:, self.support_]

    def get_support(self):
        return self.support_
