# Research methodology

## Input cohorts

The Polish UCI release uses financial records from EMIS. The original first through fifth files correspond to five through one years of forecast lead time. E01 uses the fifth file. The four remaining cohorts are audited individually. The Taiwanese UCI release contains 6,819 rows from Taiwan Economic Journal data collected between 1999 and 2009. Its bankruptcy outcome follows Taiwan Stock Exchange business rules. The exploratory reports retain a null horizon for Taiwan because the public release does not verify the same outcome interval as E01.

The Liang et al. paper describes feature-wise min–max normalization in its own study cohort. The public release has a different sample composition and contains some values outside the unit interval. Neither the public files nor the paper supply per-column inverse parameters for the release. A similar column label cannot establish equal accounting definitions, input transforms or outcome timing. The machine-readable compatibility matrix records the candidate pairings and the reason each fails the cross-country inclusion gate. E03–E07 have no metric estimates. No pooled training table is generated.

- [UCI Polish Companies Bankruptcy](https://doi.org/10.24432/C5F600)
- [UCI Taiwanese Bankruptcy Prediction](https://archive.ics.uci.edu/dataset/572/taiwanese+bankruptcy+prediction)
- [Liang et al., 2016](https://doi.org/10.1016/j.ejor.2016.01.012)

## Auditing and preprocessing

Audit files record SHA-256 hashes, dimensions, class counts, per-feature dtypes, missingness, infinite values, duplicate predictor profiles, label conflicts, near constants, extremes, and marginal target associations. The audit flags discrepancies between published Polish liabilities-to-assets and equity-to-assets. IQR flags are descriptive. Company size, firm identifiers, and row-level dates are unavailable in the local release.

Rows with identical predictor profiles and conflicting labels are quarantined from training and evaluation. Exact repeated profiles with the same label retain the first row deterministically. The audit preserves these rows. Remaining Polish records with identical minimal serving projections are grouped together throughout partitioning and training CV. This cannot identify repeated firms with different records. Taiwanese flags with ambiguous or uninformative definitions are excluded from its full reference comparison. All original CSV files are retained.

Missing and infinite observations are represented by NaN. Median imputation, quantile clipping, robust scaling, filter selection and oversampling fit inside each training fold. Linear models clip to the training 0.5th and 99.5th quantiles before scaling to limit solver sensitivity to extreme magnitudes. Trees use untrimmed ratios unless a filter needs linear preprocessing. LightGBM tests native missing values. Random oversampling repeats whole rows inside training folds. SMOTE is excluded because interpolated ratios can violate financial relationships and the source records do not permit checking synthetic statements.

## Evaluation protocol

A seeded stratified group split produces roughly 60% training, 10% calibration, 10% threshold validation and 20% final holdout. Split manifests identify original row positions and the file hash. Three stratified group folds within training compare baseline class weighting, random oversampling and unweighted models. All three primary algorithms (logistic regression, random forest and LightGBM) receive the same number of Optuna trials per configuration, with average precision as the objective. LightGBM tree count is tuned by cross-validation. Baseline and tuning fold scores are retained.

Full-source reference models also compare L1 logistic feature selection at three strengths, mutual information and correlation filtering. L1 coefficients and selected features are saved per fold. The domain configurations use four or seven ratios with statement-level inputs shared by training and inference. The winning deployment model is chosen by training-fold average precision among statement-compatible candidates. Within 0.01 AP of the best, the fewest required inputs wins, with CV AP and validation Brier used for tie-breaking. The full and Taiwanese reference models are ineligible for deployment because their required raw inputs or transforms cannot be reconstructed safely.

Sigmoid and isotonic calibration fit on the calibration subset. Their Brier scores and the raw model's Brier score are compared on threshold validation. The system selects a cutoff that maximizes F2 on the threshold validation subset, resolving ties toward the larger threshold. It displays a relative score because calibration on a historical bankruptcy sample does not establish calibration for Egyptian SMEs. Holdout AP uses the stepwise average precision definition, and PR-AUC uses trapezoidal integration. The stratified bootstrap interval for AP quantifies score sampling uncertainty under fixed observed class counts. It does not quantify geographic or temporal shift or unobserved company clustering.

## Altman and SHAP

The baseline uses Altman's four-ratio Z-double-prime for nonfinancial firms, with no emerging-market intercept. The original listed-company score requires market equity and its private manufacturing counterpart uses a sales term and different coefficients. Benchmarking uses identical complete-case holdout records for both approaches, with lower Z-double-prime treated as higher risk. Cutoffs of 1.1 and 2.6 are historical interpretive rules. Banking, insurance and missing required benchmark data lead to an unavailable result.

SHAP uses a fixed training background. The chosen model's uncalibrated output is explained in log-odds for logistic regression or LightGBM, and probability for random forest. The historical snapshot records each financial value and signed contribution relative to the reference. Contributions describe a model attribution, and their signs are neither financial advice nor causal effects.

- [Altman, 2005](https://www.unife.it/economia/lm.economia/insegnamenti/strategia-e-auditing-aziendale/offerte-di-stage/packaging-imolese-1/bibliografia-e-progetto/altman-2005/at_download/file)

## Outputs

- [Source cohort inventory](../../ml/results/dataset_inventory.json)
- [Dataset comparison](../../ml/results/dataset_comparison.csv)
- [Compatibility matrix](../../ml/results/compatibility.json)
- [Experiment results, holdout curves and feature selection](../../ml/results/experiments.json)
- [Tabular holdout results](../../ml/results/models.csv)
- [Experiment figures](../../ml/results/experiment_curves.png)
- [Global SHAP](../../ml/results/global_shap.png)
- [Model card](MODEL_CARD.md)
- [Results and comparisons](RESULTS.md)
