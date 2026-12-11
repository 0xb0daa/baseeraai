# Experiment results

All metrics below were computed on the fixed, untouched holdouts. Each experiment has its own dataset prevalence. Treat comparisons across source countries as descriptive because the sample and outcome definitions differ.

| Cohort and input configuration | Logistic regression AP | Random forest AP | LightGBM AP | Prior baseline AP |
|---|---:|---:|---:|---:|
| Poland, full | 0.3832 | 0.4784 | 0.7660 | 0.0613 |
| Poland, four deployable ratios | 0.2818 | 0.3571 | 0.3339 | 0.0613 |
| Poland, seven deployable ratios | 0.2308 | 0.3482 | 0.3151 | 0.0613 |
| Taiwan, full | 0.2817 | 0.3473 | 0.4171 | 0.0249 |

The seven-ratio Polish random forest had the best deployable training CV average precision, 0.3889. The simpler four-ratio model did not fall inside the prespecified 0.01 CV AP tolerance. On the holdout the four-ratio model had slightly higher AP, whereas the deployed model had higher recall and slightly higher ROC AUC and lower Brier score. Holdout outcomes were not used to switch models. The selected seven-ratio model's stratified bootstrap AP interval is 0.2640 to 0.4697.

With the F2-optimized validation threshold, the model detected 45 of 72 bankruptcy observations and flagged 110 of 1,103 other observations. Its precision is 0.2903, recall 0.6250, ROC AUC 0.8264, Brier score 0.04763, and F2 0.5079. The original full-feature LightGBM discriminates more strongly on this source cohort, but its required raw reporting inputs cannot be fully reconstructed from the user-facing schema.

On the same 1,172 eligible Polish holdout rows, the selected model scored 0.3508 AP and 0.8273 ROC AUC. Altman Z-double-prime scored 0.2846 AP and 0.7592 ROC AUC. The raw Altman score does not provide a bankruptcy probability, so it is not assigned a Brier score. The reported differences are descriptive. The evaluation does not establish an observed improvement in Egypt or on future time periods.

On the held-out SHAP sample, return on assets had the highest mean absolute contribution, followed by EBIT-to-assets and quick ratio. The bars reflect the forest's uncalibrated output. The study emitted convergence warnings on some logistic and L1 selection fits. Their fold scores describe the fitted finite-iteration solutions. Do not interpret all fitted coefficients as converged or stable estimates.

A separate training-only sensitivity analysis compared 120 fixed LightGBM rounds against early stopping with a maximum of 240 rounds and 25 rounds of patience. Each outer evaluation fold was independent of the inner stopping split. The comparison reused identical fitting rows in each paired fold. Mean outer-fold AP was 0.3595 versus 0.3286 in Poland and 0.4514 versus 0.4582 in Taiwan, with early stopping listed first. Mean Brier scores were 0.06260 versus 0.06094 and 0.02527 versus 0.02343. It did not affect the deployment model selection.

E01 and E02 ran successfully. E03 through E07 remain scientifically infeasible with the supplied features and outcome documentation. See the model card and methods for the interpretation of the deployment score.

- [Full experiment records and curves](../../ml/results/experiments.json)
- [Holdout models table](../../ml/results/models.csv)
- [ROC, PR, calibration, classification and SHAP summary](../../ml/results/experiment_curves.png)
- [Feature-selection stability and coefficients](../../ml/results/lasso_stability.png)
- [Input-count performance and imbalance tradeoffs](../../ml/results/selection_tradeoffs.png)
- [SHAP beeswarm](../../ml/results/global_shap.png)
- [SHAP dependence plot](../../ml/results/shap_dependence.png)
- [Model card](MODEL_CARD.md)

- [Training-only early-stopping sensitivity](../../ml/results/early_stopping.json)
