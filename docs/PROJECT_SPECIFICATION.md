# Full Production-Oriented Implementation — Explainable SME Financial Distress Prediction Platform

## 1. Role and Mission

Act as an autonomous senior software engineer, machine learning engineer, data scientist, financial risk researcher, database architect, UI/UX designer, and DevOps engineer.

Your mission is to implement our complete university graduation project from start to finish.

**Project name:** Explainable SME Financial Distress Prediction Platform

**University:** Faculty of Computers and Information, Ain Shams University.

This is not a request for an implementation plan, architecture proposal, research outline, isolated notebook, or demonstration prototype.

You are required to implement a complete, functional, integrated, tested, documented, and deployment-ready web application, including its machine learning research pipeline.

Work directly within the current repository. Create the necessary files, install appropriate dependencies, execute commands, train models, run experiments, inspect results, implement the backend and frontend, test integrations, and resolve errors.

Do not stop after generating documentation or scaffolding.

Continue through all implementation stages, subject to available computational resources and scientifically valid data.

---

# 2. Project Vision

The project is an intelligent financial decision-support platform that helps small and medium-sized enterprises assess their financial distress and bankruptcy risk using machine learning and explainable AI.

A company owner or financial analyst should be able to:

1. Register and authenticate.
2. Create and manage company profiles.
3. Upload financial statements or manually enter financial information.
4. Review and confirm extracted financial values.
5. Validate the submitted financial information.
6. Automatically calculate the financial ratios required by the selected ML model.
7. Generate a financial distress risk assessment.
8. Understand the factors contributing to the assessment using SHAP.
9. Compare the assessment with an appropriate traditional financial scoring method.
10. View financial trends and previous assessments.
11. Download professional financial assessment reports.
12. Monitor the company's financial health through an interactive dashboard.

The system is intended to assist Egyptian SMEs. However, we do not currently have a suitable Egyptian dataset.

Use international datasets and explicitly communicate this limitation.

Do not claim that the model has been empirically validated on Egyptian SMEs.

---

# 3. Confirmed Technology Stack

Use the following technologies throughout the project.

## Frontend

- Flutter Web.
- Dart.
- Material Design 3.
- Riverpod for state management.
- GoRouter for navigation.
- Dio for HTTP communication.
- fl_chart or another suitable Flutter charting library.
- Responsive desktop, tablet, and mobile browser layouts.

## Backend

- Python.
- FastAPI.
- Pydantic.
- SQLAlchemy 2.x.
- Alembic for database migrations.
- PostgreSQL.
- RESTful APIs.
- OpenAPI and Swagger documentation.
- Secure authentication and authorization.

## Machine Learning

- pandas.
- NumPy.
- SciPy.
- scikit-learn.
- imbalanced-learn.
- LightGBM.
- SHAP.
- Optuna.
- Matplotlib.
- Seaborn.
- Jupyter for exploratory research.
- MLflow or lightweight structured experiment tracking.

## Financial Statement Processing

- openpyxl for Excel files.
- pandas for CSV and structured spreadsheet processing.
- PyMuPDF or pdfplumber for text-based PDF extraction.
- OCR for scanned financial statements where necessary and feasible.
- Deterministic financial validation and account-mapping logic.

## Testing and Engineering

- pytest.
- Ruff.
- Python type hints.
- Flutter unit, widget, and integration tests.
- Git.
- GitHub Actions.
- uv for Python dependency management.
- Docker.
- Docker Compose.
- Nginx or an equivalent production reverse proxy.

Use mutually compatible dependency versions and lock them.

Do not introduce ASP.NET, unnecessary microservices, Kubernetes, or unrelated technologies.

---

# 4. Available Datasets

All datasets already exist locally in CSV format inside a dedicated dataset directory.

Inspect the repository and locate the dataset directory and files automatically.

If multiple directories are possible, expose the dataset directory through configuration rather than hardcoding an absolute path.

Do not search for additional datasets, download replacement datasets, or generate synthetic training data.

Our primary datasets are:

## 4.1 Polish Companies Bankruptcy Dataset

Official documentation:

https://archive.ics.uci.edu/dataset/365/polish+companies+bankruptcy+data

Characteristics:

- 64 financial attributes.
- Real bankruptcy-related outcomes.
- Multiple forecasting horizons.
- Financial ratios identified by attribute numbers.
- Missing financial values.

The original dataset contains the following forecasting files:

| Original file | Forecasting horizon |
|---|---|
| 1year | 5 years |
| 2year | 4 years |
| 3year | 3 years |
| 4year | 2 years |
| 5year | 1 year |

Our files are already converted to CSV.

Inspect their actual contents and identify the corresponding forecasting horizons.

Prefer the one-year forecasting dataset as the initial deployment candidate because near-term bankruptcy prediction is more practical for the application.

Use other horizons for additional research experiments where appropriate.

Do not combine different forecasting horizons without a scientifically justified methodology.

## 4.2 Taiwanese Bankruptcy Prediction Dataset

Official documentation:

https://archive.ics.uci.edu/dataset/572/taiwanese+bankruptcy+prediction

Characteristics:

- Approximately 6,819 observations.
- Approximately 95 financial predictors.
- Approximately 220 bankruptcy observations.
- Severe class imbalance.
- Precomputed financial ratios and indicators.
- Financial data collected between 1999 and 2009.

Investigate the exact target definition, feature formulas, normalization conventions, and compatibility with the Polish dataset.

## 4.3 Other Available Datasets

The dataset directory may also contain American bankruptcy data and SME Health data.

These are not primary training datasets for the current implementation.

They may be used for supplementary benchmarking, temporal robustness analysis, or pipeline testing where scientifically justified.

Do not allow these optional experiments to delay the main Polish and Taiwanese implementation.

---

# 5. Confirmed Research Methodology

Our main research methodology consists of:

1. Polish-only model training.
2. Taiwanese-only model training.
3. Financial feature harmonization.
4. Combined Polish and Taiwanese training, where compatible.
5. Feature engineering.
6. LASSO-based and other justified feature-selection methods.
7. Logistic Regression, Random Forest, and LightGBM comparison.
8. Comprehensive model evaluation.
9. Cross-country generalization analysis.
10. Final model selection.
11. Probability calibration and threshold selection.
12. SHAP explainability.
13. Traditional financial scoring comparison.
14. Integration into a complete financial assessment platform.

The final dataset configuration and winning algorithm must be selected based on experimental evidence.

Do not assume that combining datasets will necessarily improve performance.

If exact feature definitions, scaling, or prediction targets cannot be aligned, document the incompatibility and implement the best valid single-dataset model instead.

---

# 6. Stage One — Dataset Discovery and Auditing

Inspect every relevant CSV file.

Implement a reusable dataset auditing pipeline that investigates:

- Dataset dimensions.
- Column names.
- Data types.
- Target columns.
- Class distributions.
- Missing values.
- Duplicate observations.
- Infinite values.
- Constant and near-constant features.
- Outliers.
- Financial inconsistencies.
- Feature correlations.
- Potential target leakage.
- Feature scaling and normalization.
- Forecasting horizons.
- Company identifiers.
- Dataset provenance.
- SME representation.

Generate actual visualizations and statistical summaries.

Include:

- Class distribution charts.
- Missing-value charts.
- Feature distribution plots.
- Correlation heatmaps.
- Outlier analysis.
- Dataset comparison tables.

Preserve the original CSV files unchanged.

Create reproducible cleaning and transformation scripts.

Never silently remove suspicious observations or financial features.

Document every significant cleaning decision.

Required outputs:

- Dataset inventory.
- Data quality reports.
- Exploratory notebooks.
- Machine-readable dataset metadata.
- Dataset loading modules.
- Dataset validation tests.

---

# 7. Stage Two — Financial Feature Harmonization

The Polish and Taiwanese datasets contain different financial indicators.

Create a canonical financial feature schema that allows compatible ratios to be represented consistently.

## 7.1 Candidate financial ratios

Investigate the following ratios.

| Category | Financial ratio | Candidate formula |
|---|---|---|
| Liquidity | Current ratio | Current assets / Current liabilities |
| Liquidity | Quick ratio | (Current assets − Inventory) / Current liabilities |
| Liquidity | Working capital ratio | (Current assets − Current liabilities) / Total assets |
| Liquidity | Cash ratio | Cash and equivalents / Current liabilities |
| Leverage | Liabilities-to-assets | Total liabilities / Total assets |
| Leverage | Liabilities-to-equity | Total liabilities / Total equity |
| Solvency | Equity ratio | Total equity / Total assets |
| Solvency | Equity-to-liabilities | Total equity / Total liabilities |
| Profitability | Return on assets | Net income / Total assets |
| Profitability | Return on equity | Net income / Total equity |
| Profitability | Net profit margin | Net income / Revenue |
| Profitability | Gross profit margin | Gross profit / Revenue |
| Profitability | Operating profit margin | Operating income / Revenue |
| Profitability | EBIT-to-assets | EBIT / Total assets |
| Efficiency | Asset turnover | Revenue / Total assets |
| Efficiency | Inventory turnover | Cost of goods sold / Average inventory |
| Financial stability | Retained earnings ratio | Retained earnings / Total assets |
| Debt servicing | Interest coverage | EBIT / Interest expense |
| Cash flow | Operating cash flow ratio | Operating cash flow / Current liabilities |
| Cash flow | Cash-flow-to-liabilities | Operating cash flow / Total liabilities |

These are candidate financial definitions, not confirmed shared features.

Verify their actual formulas against dataset documentation.

Investigate differences such as:

- Average assets versus ending assets.
- Interest-bearing debt versus total liabilities.
- EBIT versus operating profit.
- Net sales versus total revenue.
- Raw ratios versus normalized ratios.
- Different accounting conventions.

## 7.2 Feature compatibility matrix

Create a machine-readable compatibility matrix with:

- Canonical feature name.
- Financial interpretation.
- Exact formula.
- Polish column.
- Taiwanese column.
- Required raw financial inputs.
- Financial statement source.
- Original units.
- Scaling convention.
- Compatibility classification.
- Supporting evidence.
- Known limitations.

Classify every mapping as:

- Exact equivalent.
- Reliably convertible.
- Approximate equivalent.
- Incompatible.
- Unknown.

Use only exact or reliably convertible features for the primary combined training experiments.

Do not match features solely because their names are similar.

If Taiwanese financial indicators were normalized using unavailable transformations, do not assume that raw financial ratios submitted by users can be mapped into the same feature space.

This issue must be resolved before selecting a Taiwanese or combined model for deployment.

## 7.3 Harmonized datasets

Implement dataset-specific adapters.

Generate:

- Cleaned Polish dataset.
- Cleaned Taiwanese dataset.
- Harmonized Polish dataset.
- Harmonized Taiwanese dataset.
- Combined training dataset, if scientifically valid.

Preserve source-dataset identifiers for evaluation and auditing.

Do not use dataset-origin identifiers as predictive features by default.

---

# 8. Stage Three — Financial Input Specification

Our application must accept real financial statements rather than requiring users to manually calculate financial ratios.

Create a canonical financial statement schema.

## 8.1 Balance sheet fields

Candidate fields:

- Total assets.
- Current assets.
- Non-current assets.
- Cash and cash equivalents.
- Accounts receivable.
- Inventory.
- Total liabilities.
- Current liabilities.
- Non-current liabilities.
- Short-term borrowings.
- Long-term borrowings.
- Total interest-bearing debt.
- Total equity.
- Retained earnings.

## 8.2 Income statement fields

Candidate fields:

- Revenue or net sales.
- Cost of goods sold.
- Gross profit.
- Operating expenses.
- Operating income.
- EBIT.
- EBITDA.
- Interest expense.
- Net income.

## 8.3 Cash flow statement fields

Candidate fields:

- Operating cash flow.
- Investing cash flow.
- Financing cash flow.
- Capital expenditure.

## 8.4 Financial metadata

Include:

- Reporting date.
- Reporting period start and end.
- Currency.
- Unit multiplier.
- Company industry.
- Standalone or consolidated reporting basis.

The final mandatory fields must be determined by the selected model and its financial ratios.

Do not require every candidate field.

Automatically derive the mandatory raw financial inputs from the selected feature configuration.

The same versioned feature specification must be used by:

- Training pipelines.
- Financial validation.
- Inference.
- Backend API.
- Frontend financial forms.
- Excel templates.
- Financial statement extraction.

Prevent training-serving skew.

---

# 9. Stage Four — Financial Statement Upload and Validation

Implement three financial data submission methods.

## Method A — Manual entry

Provide a guided financial form containing:

- Balance sheet section.
- Income statement section.
- Cash flow section when required.
- Financial metadata.
- Mandatory field indicators.
- Field descriptions.
- Accounting validation feedback.

## Method B — Standardized Excel template

Generate a downloadable Excel template based on the active model's required inputs.

Include:

- Standardized financial field names.
- Descriptions.
- Example values clearly marked as fictional.
- Currency and reporting period fields.
- Required and optional field indicators.
- Spreadsheet validation where appropriate.

Allow users to upload completed templates.

Validate their contents and display the extracted information before assessment.

## Method C — Existing financial statement upload

Support ordinary financial statement PDFs and structured spreadsheets.

Different companies may use different layouts and account names.

Implement a financial account-mapping pipeline:

1. Upload the document.
2. Validate its type and size.
3. Extract available text and tables.
4. Identify financial statement sections.
5. Identify financial account labels and amounts.
6. Map account labels to canonical financial fields.
7. Preserve source-page or cell references where available.
8. Display extracted values for user verification.
9. Allow manual correction.
10. Validate the confirmed financial data.
11. Calculate the required ratios.
12. Generate the assessment.

Support common English and Arabic financial account labels where feasible.

Do not promise universal extraction accuracy across arbitrary financial statement formats.

If extraction is uncertain or incomplete, require user correction.

Never send unverified extracted values directly into the ML model.

## Financial validation rules

Implement:

- Required-field validation.
- Numeric and finite-value validation.
- Currency consistency.
- Unit normalization.
- Reporting-period alignment.
- Accounting identity checks.
- Financially meaningful negative-value handling.
- Zero-denominator handling.
- Suspicious-value warnings.
- Missing mandatory field rejection.

Validate the accounting identity:

`Total Assets = Total Liabilities + Total Equity`

Use a documented rounding tolerance.

Do not reject legitimate negative equity or net losses.

Do not replace missing financial inputs with zero.

Provide informative errors and warnings.

---

# 10. Stage Five — Experimental Design

Establish a leakage-free experimental protocol.

## Dataset splitting

Use appropriate stratified training, validation, and test splits for Polish and Taiwanese datasets where temporal and company identifiers are unavailable.

Prefer grouped or temporal validation if the actual datasets support it.

Document split limitations.

Use stratified cross-validation within the training process.

Preserve untouched final test sets.

## Leakage prevention

Ensure that:

- Imputation is fitted on training data only.
- Scaling is fitted on training data only.
- Feature selection occurs within training folds.
- Resampling occurs within training folds.
- Hyperparameter optimization does not access test labels.
- Threshold selection does not access test labels.
- Calibration does not access final test labels.
- Duplicate observations do not create artificial performance.
- Cross-country test data remain independent.

Use reproducible random seeds and versioned split manifests.

---

# 11. Stage Six — Feature Engineering

Implement reusable financial feature engineering modules.

Investigate:

- Financial ratio calculation.
- Liquidity indicators.
- Profitability indicators.
- Leverage indicators.
- Solvency indicators.
- Efficiency indicators.
- Cash flow indicators.
- Financially justified interaction features.
- Appropriate nonlinear transformations.
- Missingness indicators where useful.
- Redundant financial ratios.
- Highly correlated features.

Do not generate arbitrary polynomial features without financial or experimental justification.

Investigate outliers carefully because extreme financial values may represent genuine distress signals.

Implement appropriate preprocessing pipelines for each algorithm.

For example:

- Logistic Regression: imputation and scaling.
- Random Forest: suitable missing-value handling without unnecessary scaling.
- LightGBM: investigate native missing-value handling and other justified preprocessing.

---

# 12. Stage Seven — Feature Selection

Feature selection is a central research component.

Implement and compare:

1. Domain-driven financial feature selection.
2. LASSO-style feature selection using L1-regularized Logistic Regression.
3. Elastic Net where useful.
4. Mutual information.
5. Correlation-based redundancy removal.
6. Permutation importance.
7. Tree-based feature importance.

Use SHAP primarily for explanation and supplementary feature-importance analysis.

For binary classification, implement L1-regularized classification rather than ordinary linear-regression LASSO.

Tune regularization strength appropriately.

Perform all data-driven feature selection within training folds.

Investigate feature-selection stability across cross-validation folds.

Compare three configurations:

## Configuration A — Full-feature models

Use all legitimate available features independently for each dataset.

Purpose: establish reference predictive performance.

## Configuration B — Harmonized-feature models

Use verified financial features shared across compatible datasets.

Purpose: enable cross-country and combined training experiments.

## Configuration C — Minimal-input models

Use a compact set of financial ratios that can be calculated from accessible financial statement fields.

Purpose: maximize practical deployability.

Generate:

- Selected feature tables.
- LASSO coefficient plots.
- Feature-selection stability plots.
- Feature-importance charts.
- Performance-versus-feature-count charts.
- Performance-versus-required-raw-input-count charts.

Optimize both predictive performance and practical financial input requirements.

---

# 13. Stage Eight — Machine Learning Algorithms

Implement exactly three primary candidate algorithms.

## 13.1 Logistic Regression

Use as an interpretable statistical baseline.

Investigate:

- L1 regularization.
- L2 regularization.
- Elastic Net where appropriate.
- Class weighting.
- Regularization strength.
- Standardization.

## 13.2 Random Forest

Investigate:

- Number of estimators.
- Maximum tree depth.
- Minimum samples per split.
- Minimum samples per leaf.
- Maximum features.
- Class weighting.

## 13.3 LightGBM

Investigate:

- Number of estimators.
- Learning rate.
- Number of leaves.
- Maximum depth.
- Minimum child samples.
- Feature subsampling.
- Row subsampling.
- L1 and L2 regularization.
- Positive-class weighting.
- Early stopping using appropriate validation data.

Also implement a DummyClassifier as a non-informative evaluation baseline.

Do not introduce XGBoost, neural networks, or additional primary algorithms unless explicitly justified and kept outside the main comparison.

Use Optuna or an appropriate search strategy for hyperparameter optimization.

Give each primary algorithm a comparable tuning budget.

Record all configurations and actual experimental results.

---

# 14. Stage Nine — Class Imbalance

Investigate the following strategies:

- Untreated class imbalance.
- Class weighting.
- Model-specific positive-class weighting.
- Random oversampling.
- SMOTE where financially appropriate.
- Threshold optimization.

Apply resampling only inside training folds.

Never balance validation or test datasets artificially.

Investigate whether synthetic financial ratios violate accounting relationships or create implausible observations.

Compare the impact of imbalance strategies on minority-class detection, discrimination, calibration, and generalization.

Select the strategy based on experimental evidence.

---

# 15. Stage Ten — Dataset Combination Experiments

Implement the following core experiment matrix.

| Experiment | Training dataset | Evaluation dataset |
|---|---|---|
| E01 | Polish | Held-out Polish |
| E02 | Taiwanese | Held-out Taiwanese |
| E03 | Polish | Taiwanese |
| E04 | Taiwanese | Polish |
| E05 | Combined Polish + Taiwanese | Held-out Polish |
| E06 | Combined Polish + Taiwanese | Held-out Taiwanese |
| E07 | Combined Polish + Taiwanese | Combined held-out evaluation |

For E03–E07, require verified feature and target compatibility.

For each applicable experiment, compare:

- Logistic Regression.
- Random Forest.
- LightGBM.
- Relevant feature configurations.
- Relevant imbalance strategies.

Conduct full-feature experiments independently before comparing harmonized-feature experiments.

For combined training:

- Split each source dataset before pooling.
- Combine only training subsets.
- Preserve independent source-specific validation and test subsets.
- Investigate source weighting.
- Investigate distribution shift.
- Investigate negative transfer.
- Evaluate each country separately.
- Do not rely exclusively on aggregated metrics.

Cross-country experiments must use source-trained preprocessing without fitting on target test observations.

Do not fabricate results for incompatible experiments.

Mark scientifically infeasible experiments explicitly and continue with the remaining valid implementation.

---

# 16. Stage Eleven — Comprehensive Model Evaluation

Evaluate all candidate models using actual experimental results.

Report:

- Accuracy.
- Balanced accuracy.
- Precision.
- Recall.
- Specificity.
- F1-score.
- F2-score.
- ROC-AUC.
- Average precision.
- PR-AUC, clearly specifying its calculation.
- Matthews correlation coefficient.
- Brier score.
- Confusion matrix.
- Positive-class prevalence.

Do not use accuracy as the primary selection metric.

Generate publication-quality figures:

- ROC curves.
- Precision-recall curves.
- Confusion matrices.
- Model comparison charts.
- Cross-validation distributions.
- Feature-selection comparisons.
- Dataset-combination comparisons.
- Cross-country generalization heatmaps.
- Calibration curves.
- Threshold-performance curves.

Report confidence intervals where appropriate.

Distinguish between statistically meaningful improvements and negligible metric differences.

Create structured CSV and JSON experiment outputs that can be consumed by the application.

All displayed research metrics must originate from actual experiments.

Never hardcode impressive-looking performance numbers.

---

# 17. Stage Twelve — Model Selection and Calibration

Select the final deployment model using:

- Minority-class predictive performance.
- ROC-AUC.
- PR-AUC or average precision.
- Recall and F1/F2.
- Calibration.
- Cross-country generalization.
- Number of required financial inputs.
- Explainability.
- Computational efficiency.
- Scientific validity.

Select the model and configuration using training and validation evidence.

Use untouched test data for final evaluation.

Do not repeatedly inspect final test performance to choose the winner.

Investigate probability calibration using:

- Sigmoid or Platt calibration.
- Isotonic calibration when sufficient data exist.

Evaluate calibration using Brier scores and reliability curves.

Select classification thresholds using validation data and documented decision criteria.

The initial user-facing classification may be:

- Lower predicted risk.
- Higher predicted risk.

Introduce additional risk categories only if supported by a defensible threshold policy.

Do not describe a company as guaranteed safe.

If calibrated probabilities are not reliable, display a model risk score instead of claiming an absolute bankruptcy probability.

Package the selected model together with:

- Fitted preprocessing pipeline.
- Selected feature list.
- Financial ratio definitions.
- Input schema.
- Calibration artifact.
- Classification threshold.
- Model version.
- Dataset configuration.
- Evaluation metadata.
- Model card.

---

# 18. Stage Thirteen — Traditional Financial Scoring

Implement an appropriate Altman financial scoring benchmark.

Investigate:

- Original Altman Z-score.
- Private-company Z′-score.
- Z″-score where appropriate.

Select a variant according to company characteristics, available financial variables, and documented applicability.

Do not assume the original Altman formula is suitable for every SME.

Compare the selected ML model with the applicable traditional scoring method using identical eligible evaluation observations.

Ensure the score direction is correct when evaluating bankruptcy as the positive class.

In the user dashboard, show:

- Traditional financial score.
- Applicable interpretation.
- ML risk assessment.
- Differences between the two approaches.
- Relevant limitations.

If required traditional scoring inputs are missing, display that the benchmark is unavailable rather than fabricating a score.

---

# 19. Stage Fourteen — Explainable AI Using SHAP

Implement SHAP explanations for the selected model.

## Global explainability

Generate:

- Global feature importance.
- SHAP summary plots.
- Beeswarm plots.
- Dependence plots.
- Feature contribution distributions.
- Explanation stability analysis where feasible.

## Local explainability

For every company assessment, generate:

- Financial feature names.
- Actual financial feature values.
- SHAP contribution values.
- Baseline model output.
- Factors increasing predicted risk.
- Factors decreasing predicted risk.
- Local waterfall or contribution chart.

Use an appropriate explainer for the selected algorithm.

Explain whether SHAP values correspond to probability, log-odds, or another model output.

If explanations describe the uncalibrated model rather than calibrated probabilities, communicate that distinction.

Never present SHAP as causal evidence.

Generate deterministic, financially understandable descriptions from verified model outputs.

For example:

- A high liabilities-to-assets ratio contributed toward higher predicted risk.
- Positive profitability contributed toward lower predicted risk.

Do not guarantee that changing an individual ratio will prevent bankruptcy.

---

# 20. Stage Fifteen — Software Architecture

Implement a pragmatic layered modular monolith.

Use Python and FastAPI for the main backend and integrate the ML inference pipeline directly as an internal Python module.

Do not create a separate ML microservice unless there is a demonstrated operational need.

Organize the system into three main architectural layers.

## Presentation Layer

- Flutter Web.
- User interfaces.
- Navigation.
- Financial forms.
- Dashboards.
- Charts.
- Reports.
- API communication.

## Business Layer

- FastAPI application.
- Authentication.
- Authorization.
- Company management.
- Financial statement processing.
- Financial validation.
- Financial ratio calculation.
- Assessment orchestration.
- ML inference.
- SHAP explainability.
- Traditional scoring.
- Reporting.
- Administrative operations.

## Data Layer

- PostgreSQL.
- SQLAlchemy repositories or equivalent persistence modules.
- Financial statement records.
- Assessment history.
- User and company records.
- Model metadata.
- Secure document storage.
- Model artifacts.
- Audit logs.

Maintain clear module boundaries.

Keep HTTP routes thin.

Separate business logic from persistence and API concerns.

Do not duplicate financial formulas between Flutter and Python.

The backend is the authoritative source of financial validation, feature calculation, and assessment results.

---

# 21. Stage Sixteen — Database Implementation

Implement a PostgreSQL database using SQLAlchemy and Alembic.

Include appropriate entities for:

## Users

- ID.
- Name.
- Email.
- Password hash.
- Role.
- Account status.
- Created and updated timestamps.

## Companies

- ID.
- Owner or membership relationship.
- Company name.
- Industry.
- Country.
- Company size information.
- Preferred currency.
- Created and updated timestamps.

## Company memberships

- User ID.
- Company ID.
- Role.
- Permissions.

## Financial reporting periods

- Company ID.
- Reporting start date.
- Reporting end date.
- Currency.
- Unit multiplier.
- Reporting basis.

## Financial statements

- Reporting period ID.
- Statement type.
- Source document reference.
- Validated financial values.
- Verification status.
- Created and updated timestamps.

## Uploaded documents

- Company ID.
- Storage reference.
- File metadata.
- Extraction status.
- Verification status.

## Assessments

- Company ID.
- Financial statement snapshot.
- Assessment status.
- Model version.
- Feature schema version.
- Prediction target.
- Forecasting horizon.
- Risk score.
- Calibrated probability where supported.
- Risk category.
- Threshold.
- Traditional financial score where applicable.
- Created timestamp.

## Assessment features and explanations

- Assessment ID.
- Calculated financial ratios.
- SHAP contributions.
- Explanation metadata.
- Financial warnings.

## Model versions

- Model identifier.
- Algorithm.
- Training dataset configuration.
- Selected features.
- Evaluation metrics.
- Threshold policy.
- Artifact reference.
- Activation status.
- Created timestamp.

## Audit events

- User ID.
- Company ID where relevant.
- Action.
- Timestamp.
- Relevant non-sensitive metadata.

Use appropriate primary keys, foreign keys, unique constraints, indexes, and transactions.

Preserve historical assessment snapshots.

A future model update must not silently modify previously generated assessments.

Generate and apply database migrations.

Provide an ER diagram and database documentation.

---

# 22. Stage Seventeen — Backend API

Implement a complete versioned REST API.

Use the `/api/v1` prefix.

## Authentication

- POST `/auth/register`
- POST `/auth/login`
- POST `/auth/refresh`
- POST `/auth/logout`
- GET `/auth/me`

Implement secure password hashing and token handling.

## Company management

- GET `/companies`
- POST `/companies`
- GET `/companies/{company_id}`
- PATCH `/companies/{company_id}`
- DELETE `/companies/{company_id}`

## Financial statements

- GET `/companies/{company_id}/financial-periods`
- POST `/companies/{company_id}/financial-periods`
- GET `/financial-periods/{period_id}`
- POST `/financial-periods/{period_id}/statements`
- PATCH `/statements/{statement_id}`
- POST `/statements/{statement_id}/validate`
- GET `/financial-input-schema`
- GET `/financial-template`

## Document uploads

- POST `/companies/{company_id}/documents`
- GET `/documents/{document_id}`
- GET `/documents/{document_id}/extraction`
- POST `/documents/{document_id}/confirm`

## Assessments

- POST `/companies/{company_id}/assessments`
- GET `/companies/{company_id}/assessments`
- GET `/assessments/{assessment_id}`
- GET `/assessments/{assessment_id}/explanation`
- GET `/assessments/{assessment_id}/report`

## Dashboard

- GET `/companies/{company_id}/dashboard`
- GET `/companies/{company_id}/financial-trends`
- GET `/companies/{company_id}/risk-history`

## Model information

- GET `/model/info`
- GET `/model/schema`
- GET `/model/metrics`

## Administration

- GET `/admin/models`
- GET `/admin/models/{model_id}`
- POST `/admin/models/{model_id}/activate`
- GET `/admin/experiments`
- GET `/admin/audit-events`

## Health

- GET `/health/live`
- GET `/health/ready`

Adapt endpoint details when necessary, while maintaining consistent API conventions.

Implement:

- Request and response schemas.
- Authorization.
- Pagination.
- Filtering.
- Structured errors.
- Input validation.
- API documentation.
- Integration tests.

Do not expose unrestricted model-management endpoints to ordinary users.

---

# 23. Stage Eighteen — Flutter Web Application

Implement a complete, responsive, professional financial analytics application.

Use a consistent visual design system.

Preferred design direction:

- Professional fintech aesthetic.
- Clean and modern layouts.
- Navy, white, slate, and restrained teal accents.
- Clear financial charts.
- Accessible typography.
- Consistent spacing.
- Meaningful risk indicators.
- Responsive navigation.
- Light and dark themes where feasible.

Avoid generic template-looking pages, unnecessary gradients, and excessive animations.

## 23.1 Authentication screens

Implement:

- Login.
- Registration.
- Session handling.
- Account settings.
- Secure logout.
- Validation and error states.

## 23.2 Main dashboard

Display:

- Selected company.
- Latest financial risk assessment.
- Latest reporting period.
- Current model version.
- Key financial indicators.
- Risk history chart.
- Financial ratio trends.
- Recent assessments.
- Important financial warnings.
- Quick actions for new assessments and statement uploads.

If no assessment exists, display an appropriate empty state.

Do not generate fictional dashboard metrics.

## 23.3 Company management

Implement:

- Company list.
- Company creation.
- Company profile.
- Company editing.
- Company switching.
- Company-specific financial records.

## 23.4 New assessment workflow

Implement a multi-step wizard.

Step 1: Select company and reporting period.

Step 2: Choose input method:

- Manual entry.
- Excel upload.
- Existing financial statement upload.

Step 3: Enter or review extracted financial values.

Step 4: Resolve validation errors and missing mandatory fields.

Step 5: Review calculated financial ratios.

Step 6: Confirm and generate the assessment.

Step 7: Display the assessment result.

Provide clear progress indicators, loading states, and recoverable error handling.

## 23.5 Assessment result page

Display:

- Predicted risk category.
- Model risk score.
- Calibrated probability only where supported.
- Forecasting horizon.
- Assessment date.
- Model version.
- Important financial ratios.
- SHAP explanation chart.
- Factors increasing predicted risk.
- Factors decreasing predicted risk.
- Traditional financial scoring comparison.
- Financial validation warnings.
- Model applicability limitations.
- Download report action.

Do not use arbitrary risk categories or misleading probability labels.

## 23.6 Assessment history

Implement:

- Paginated assessment table.
- Date filters.
- Risk-category filters.
- Company filters where applicable.
- Assessment details.
- Historical risk charts.
- Comparison between assessments.
- Report downloads.

Historical results must reflect the model version originally used.

## 23.7 Financial analytics

Implement charts for available indicators, such as:

- Total assets.
- Total liabilities.
- Equity.
- Revenue.
- Net income.
- Liquidity ratios.
- Profitability ratios.
- Leverage ratios.
- Risk scores over time.

Use actual historical financial data.

Do not imply a trend when only one reporting period exists.

## 23.8 Research and model transparency dashboard

Provide an administrative or research-oriented dashboard displaying actual experimental results.

Include:

- Dataset overview.
- Class distributions.
- Logistic Regression, Random Forest, and LightGBM comparison.
- Dataset combination experiments.
- Feature-selection results.
- ROC curves.
- Precision-recall curves.
- Confusion matrices.
- Calibration curves.
- Selected model information.
- Global SHAP feature importance.
- Research limitations.

This dashboard should be suitable for demonstrating the project's scientific contribution to our academic supervisor.

Keep the ordinary SME dashboard separate from technical research metrics.

---

# 24. Stage Nineteen — Financial Assessment Reports

Implement downloadable PDF reports.

Every report should contain:

1. Company information.
2. Financial reporting period.
3. Assessment date.
4. Executive financial assessment summary.
5. Model risk score or calibrated probability.
6. Risk classification.
7. Forecasting horizon.
8. Submitted financial information.
9. Calculated financial ratios.
10. SHAP-based explanation.
11. Major factors increasing predicted risk.
12. Major factors decreasing predicted risk.
13. Traditional financial scoring comparison.
14. Historical comparison where available.
15. Model version.
16. Data validation warnings.
17. Model applicability limitations.
18. Decision-support disclaimer.

Use professional formatting, tables, and charts.

Generate reports from stored assessment snapshots.

Do not recompute historical assessments using a newer model.

Optionally provide CSV or Excel export for financial records and assessment history.

---

# 25. Stage Twenty — Security and Privacy

Implement security appropriate for a production-oriented financial application.

Include:

- Argon2id or another appropriate secure password hashing algorithm.
- Short-lived access tokens.
- Secure refresh-token handling and rotation.
- Appropriate browser session storage strategy.
- Role-based authorization.
- Company-level resource authorization.
- Protection against cross-company data access.
- HTTPS deployment configuration.
- Restrictive CORS configuration.
- Input validation.
- Upload size and file-type restrictions.
- Safe document parsing.
- Rate limiting for sensitive endpoints.
- Secret management through environment variables.
- Secure database connections.
- Audit logging.
- Error handling without exposing internal stack traces.
- Document retention and deletion policies.
- Backup and recovery documentation.

Treat financial statements as sensitive information.

Do not send uploaded company documents to external AI services without explicit authorization.

Do not execute spreadsheet macros or embedded document content.

Protect against malicious files, unsafe archive expansion, path traversal, and resource exhaustion.

Do not log passwords, authentication tokens, or unnecessary financial values.

---

# 26. Stage Twenty-One — Model Reliability and Production Inference

Implement a reusable inference service inside the backend.

The prediction workflow must be:

1. Authenticate and authorize the request.
2. Retrieve confirmed financial data.
3. Validate the active model's required inputs.
4. Calculate canonical financial ratios.
5. Apply the fitted preprocessing pipeline.
6. Apply the selected feature configuration.
7. Run the selected model.
8. Apply calibration where supported.
9. Apply the documented classification threshold.
10. Generate SHAP explanations.
11. Calculate the traditional financial score where applicable.
12. Persist the assessment and financial snapshot.
13. Return the structured result.

Load trusted model artifacts during application initialization.

Do not retrain the model during prediction requests.

Implement:

- Artifact versioning.
- Schema compatibility checks.
- Artifact integrity verification.
- Inference error handling.
- Readiness checks.
- Prediction consistency tests.
- Out-of-distribution warnings or abstention where scientifically justified.

If no valid trained model exists, the application must explicitly report that prediction is unavailable.

Never substitute a dummy prediction and present it as a real assessment.

---

# 27. Stage Twenty-Two — Testing

Implement comprehensive automated tests.

## Machine learning tests

- Dataset loaders.
- Dataset schema validation.
- Financial feature mapping.
- Financial ratio calculations.
- Missing-value handling.
- Leakage prevention.
- Reproducible data splitting.
- Feature-selection pipelines.
- Model serialization.
- Prediction consistency.
- SHAP explanation generation.

## Backend tests

- Registration and authentication.
- Token refresh.
- Authorization.
- Company isolation.
- Financial statement validation.
- Document upload validation.
- Assessment creation.
- Assessment history.
- Dashboard responses.
- PDF report generation.
- Database transactions.
- Model readiness.

## Frontend tests

- Authentication forms.
- Navigation.
- Company selection.
- Financial input forms.
- Upload workflow.
- Validation feedback.
- Dashboard states.
- Assessment result rendering.
- History filtering.
- API error handling.

## End-to-end tests

Verify the complete user journey:

Register → Login → Create company → Submit financial statement → Validate inputs → Generate real ML assessment → View SHAP explanations → View history → Download PDF report.

Use isolated test databases and clearly labeled fictional test financial statements.

Do not use fabricated training results.

---

# 28. Stage Twenty-Three — Deployment and DevOps

Provide a deployment-ready environment using Docker and Docker Compose.

Include services for:

- Flutter Web application served as static production assets.
- FastAPI backend.
- PostgreSQL database.
- Reverse proxy where appropriate.

Configure:

- Environment variables.
- Persistent database storage.
- Persistent document storage.
- Model artifact storage.
- Health checks.
- Database migrations.
- Startup dependencies.
- Production build settings.
- Resource limits where appropriate.
- Structured application logging.

Provide:

- Development Docker Compose configuration.
- Production Docker Compose configuration.
- `.env.example`.
- Backend Dockerfile.
- Frontend Dockerfile.
- Reverse proxy configuration.
- HTTPS deployment instructions.
- Database backup and restore instructions.

Implement GitHub Actions workflows for:

- Python linting.
- Python tests.
- Flutter analysis.
- Flutter tests.
- Application builds.
- Docker image build verification.

Keep model training as a separate reproducible workflow rather than retraining automatically whenever the web application starts.

Do not commit secrets or private financial statements.

---

# 29. Repository Structure

Adapt the following structure to the existing repository.

```text
sme-financial-distress/
├── AGENTS.md
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── docker-compose.prod.yml
├── datasets/
│   └── existing CSV datasets
├── backend/
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── Dockerfile
│   ├── alembic/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   ├── auth/
│   │   ├── users/
│   │   ├── companies/
│   │   ├── financials/
│   │   ├── documents/
│   │   ├── assessments/
│   │   ├── dashboards/
│   │   ├── reports/
│   │   ├── administration/
│   │   ├── database/
│   │   └── ml/
│   │       ├── inference/
│   │       ├── features/
│   │       ├── explainability/
│   │       └── artifacts/
│   └── tests/
├── ml/
│   ├── configs/
│   ├── notebooks/
│   ├── src/
│   │   ├── data/
│   │   ├── auditing/
│   │   ├── harmonization/
│   │   ├── features/
│   │   ├── preprocessing/
│   │   ├── selection/
│   │   ├── training/
│   │   ├── tuning/
│   │   ├── evaluation/
│   │   ├── calibration/
│   │   └── explainability/
│   ├── scripts/
│   ├── tests/
│   ├── artifacts/
│   └── results/
├── frontend/
│   ├── pubspec.yaml
│   ├── Dockerfile
│   ├── lib/
│   │   ├── core/
│   │   ├── routing/
│   │   ├── theme/
│   │   ├── shared/
│   │   └── features/
│   │       ├── auth/
│   │       ├── companies/
│   │       ├── dashboard/
│   │       ├── financials/
│   │       ├── assessments/
│   │       ├── history/
│   │       ├── reports/
│   │       └── research/
│   ├── test/
│   └── integration_test/
├── shared/
│   └── financial-schemas/
├── docs/
│   ├── architecture/
│   ├── research/
│   ├── api/
│   ├── database/
│   ├── deployment/
│   └── user-guide/
├── infrastructure/
│   └── nginx/
└── .github/
    └── workflows/
```

Avoid duplicating financial formulas or feature definitions between the research pipeline and backend inference.

Extract shared Python modules where appropriate.

Preserve existing dataset files and useful repository content.

---

# 30. Academic and Research Deliverables

Generate actual research documentation suitable for our graduation thesis and supervisor presentations.

Include:

1. Dataset inventory.
2. Dataset quality analysis.
3. Financial feature dictionary.
4. Financial feature compatibility matrix.
5. Prediction target specification.
6. Mandatory financial input specification.
7. Feature engineering methodology.
8. LASSO feature-selection analysis.
9. Model comparison results.
10. Class imbalance experiments.
11. Dataset combination experiments.
12. Cross-country evaluation.
13. Traditional financial scoring comparison.
14. Probability calibration analysis.
15. SHAP explainability analysis.
16. Final model-selection justification.
17. Model card.
18. Software architecture documentation.
19. Database ER diagram.
20. System and assessment sequence diagrams.
21. API documentation.
22. Testing report.
23. Deployment guide.
24. User manual.
25. Research limitations and future work.

Use verified research references where needed.

Do not fabricate papers, citations, DOIs, model results, or research novelty claims.

Generate publication-quality figures and tables using actual experiment outputs.

---

# 31. Execution Requirements

You are responsible for implementing the project, not merely describing how it should be implemented.

Follow this execution order:

1. Inspect the repository and datasets.
2. Establish the development environment.
3. Audit the datasets.
4. Verify financial feature compatibility.
5. Implement financial feature engineering.
6. Implement preprocessing and evaluation protocols.
7. Train baseline models.
8. Implement feature selection.
9. Optimize Logistic Regression, Random Forest, and LightGBM.
10. Conduct valid dataset combination experiments.
11. Evaluate and select the final model.
12. Calibrate and package the model.
13. Implement SHAP explanations.
14. Finalize the mandatory financial input schema.
15. Implement the database.
16. Implement the FastAPI backend.
17. Implement financial statement upload and validation.
18. Integrate the trained model.
19. Implement the Flutter Web application.
20. Implement dashboards and historical analytics.
21. Implement PDF reports.
22. Implement security controls.
23. Run automated tests.
24. Resolve integration errors.
25. Build Docker deployment configurations.
26. Verify the complete application.
27. Complete the documentation.

Independent software modules may be developed in parallel with ML experiments.

However, do not finalize financial input forms or production prediction behavior until the deployed model's feature schema is established.

For each stage:

- Implement the actual code.
- Run relevant commands.
- Inspect actual outputs.
- Fix encountered errors.
- Execute tests.
- Record findings.
- Update the implementation progress.

Do not stop after completing only the first stage.

Maintain a persistent `docs/IMPLEMENTATION_STATUS.md` file containing:

- Completed stages.
- Current stage.
- Remaining stages.
- Actual experimental results.
- Important technical decisions.
- Blockers.
- Commands required to resume.
- Test status.

Create an `AGENTS.md` file that allows future Codex sessions to continue the implementation consistently.

If execution limits prevent completing everything in one session, leave the repository in a working state, record the precise continuation point, and resume from that point in the next session.

---

# 32. Definition of Done

The project is considered complete when the following acceptance criteria are satisfied.

## Machine learning

- Existing CSV datasets are loaded and audited.
- Financial feature definitions are documented.
- Polish and Taiwanese compatibility is investigated.
- Scientifically valid dataset combination experiments are executed.
- Feature engineering is implemented.
- LASSO-based feature selection is implemented.
- Logistic Regression is trained and evaluated.
- Random Forest is trained and evaluated.
- LightGBM is trained and evaluated.
- The final model is selected using actual evidence.
- Calibration and threshold selection are implemented.
- SHAP explanations are functional.
- The final inference pipeline is packaged and versioned.

## Backend

- FastAPI starts successfully.
- PostgreSQL migrations run successfully.
- Authentication and authorization work.
- Companies and financial records can be managed.
- Financial statements can be submitted and validated.
- Real trained-model predictions can be generated.
- Assessment results are persisted.
- History and dashboard APIs work.
- PDF reports can be generated.

## Frontend

- Flutter Web builds successfully.
- Authentication works.
- Company management works.
- Financial statement submission works.
- Assessment generation works.
- Risk assessment results are displayed.
- SHAP explanations are displayed.
- Historical assessments are accessible.
- Financial dashboards display real data.
- Reports can be downloaded.
- Research results are displayed from actual experiment outputs.

## Engineering

- Automated tests pass.
- Production builds succeed.
- Docker Compose configuration is functional.
- Documentation is complete.
- No secrets are committed.
- No fake prediction results are presented.
- No critical unresolved integration errors remain.

## Production-readiness limitations

Deployment-ready engineering does not automatically establish suitability for real-world financial decisions.

Document remaining requirements for actual commercial use, including independent model validation, Egyptian SME applicability, security review, privacy compliance, operational monitoring, and any required financial or regulatory review.

Do not conceal unresolved scientific or operational limitations.

---

# 33. Final Instructions

Start implementing immediately.

Do not respond with only an architecture diagram, a proposed file structure, or an implementation roadmap.

Use the existing local CSV datasets.

Implement the complete research pipeline, train and evaluate the actual models, select the best scientifically defensible model, and build the complete integrated web application around it.

Make reasonable engineering decisions independently when they do not affect scientific validity or user safety.

When a critical scientific assumption cannot be verified, document the issue, choose a defensible alternative, and continue implementing unaffected components.

Prioritize correctness, reproducibility, maintainability, security, practical usability, and honest communication of financial risk.

Our goal is a complete, professional, explainable financial distress prediction platform that demonstrates both strong machine learning research and high-quality software engineering.

Begin now.
