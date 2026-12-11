# Model card

| Property | Value |
|---|---|
| Model version | pl-1y-forest-1.0-271c8dba |
| Algorithm | Random forest |
| Prediction target | Bankruptcy within one year |
| Training source | polish_bankruptcy_5year.csv |
| Active features | current_ratio, working_capital_ratio, liabilities_assets, roa, quick_ratio, ebit_assets, asset_turnover |
| Calibration | sigmoid |
| Classification cutoff | 0.114894 |
| Holdout average precision | 0.3482 |
| Holdout ROC AUC | 0.8264 |
| Recall at the chosen threshold | 0.625 |
| Precision at the chosen threshold | 0.2903 |
| Holdout Brier score | 0.04763 |

The nine mandatory accounts for this feature set are total assets, current assets, inventory, total liabilities, current liabilities, book equity, net income, EBIT, and net sales. Book equity and total liabilities support accounting identity validation. Retained earnings can additionally enable the traditional score.

The complete-ratio holdout sensitivity check included 1172 of 1175 observations and 72 positive cases. Average precision was 0.3508 and ROC AUC was 0.8273. Published ratios cannot establish that a company's submitted statements would pass accounting validation.

The model is for annual financial decision support on historically observed Polish company ratios. There is no independent validation on Egyptian SMEs, no verified size stratum, and no temporal or firm-level holdout because the identifiers are absent. The Taiwanese release used different definitions and transformations. No claim of cross-country transfer or absolute probability is supported.

The model uses a training-fitted forest and calibration curve. TreeSHAP attributes the positive-class output of the forest on its uncalibrated probability scale. The user sees a historical relative score, a binary classification, and warnings if ratios are outside the central 99% of the training distribution. The model does not update during request handling.

The artifact manifest records integrity, definitions, thresholds and metrics. The split manifest and full experiment record allow replay from immutable local CSVs.

- [Artifact manifest](../../ml/artifacts/active.json)
- [Complete-ratio holdout check](../../ml/results/complete_ratio_holdout.json)
- [Methods and limitations](METHODOLOGY.md)
