# Polish Companies Bankruptcy — data dictionary

Source: Tomczak, S. (2016). *Polish Companies Bankruptcy [Dataset]*, UCI Machine Learning Repository, https://doi.org/10.24432/C5F600 (CC BY 4.0). Introductory paper: Zięba, Tomczak & Tomczak (2016), *Ensemble boosted trees with synthetic features generation in application to bankruptcy prediction*, Expert Systems with Applications 57:269-279.

Data source of the original study: EMIS Emerging Markets Information Service. Bankrupt companies observed 2000–2012; non-bankrupt companies 2007–2013.

## Files (one per forecasting horizon)

- `polish_bankruptcy_1year.csv` — 7,027 companies, 271 bankrupt (3.86%), 5,835 missing values. ratios from year 1 of the window; label = bankruptcy within the next 5 years.
- `polish_bankruptcy_2year.csv` — 10,173 companies, 400 bankrupt (3.93%), 12,157 missing values. ratios from year 2 of the window; label = bankruptcy within the next 4 years.
- `polish_bankruptcy_3year.csv` — 10,503 companies, 495 bankrupt (4.71%), 9,888 missing values. ratios from year 3 of the window; label = bankruptcy within the next 3 years.
- `polish_bankruptcy_4year.csv` — 9,792 companies, 515 bankrupt (5.26%), 8,776 missing values. ratios from year 4 of the window; label = bankruptcy within the next 2 years.
- `polish_bankruptcy_5year.csv` — 5,910 companies, 410 bankrupt (6.94%), 4,666 missing values. ratios from year 5 of the window; label = bankruptcy within the next 1 year.

## Columns

Every feature is a financial ratio (dimensionless) or a count in days, computed from one fiscal year's statements. Missing values are empty cells (originally `?` in the ARFF).

| CSV column | UCI ref | Definition |
|---|---|---|
| `net_profit_to_total_assets` | X1 | net profit / total assets |
| `total_liabilities_to_total_assets` | X2 | total liabilities / total assets |
| `working_capital_to_total_assets` | X3 | working capital / total assets |
| `current_assets_to_st_liabilities` | X4 | current assets / short-term liabilities |
| `quick_assets_minus_stl_to_opex_cash_basis_days` | X5 | (cash + short-term securities + receivables - short-term liabilities) / (operating expenses - depreciation) * 365 |
| `retained_earnings_to_total_assets` | X6 | retained earnings / total assets |
| `ebit_to_total_assets` | X7 | EBIT / total assets |
| `book_equity_to_total_liabilities` | X8 | book value of equity / total liabilities |
| `sales_to_total_assets` | X9 | sales / total assets |
| `equity_to_total_assets` | X10 | equity / total assets |
| `gross_profit_plus_extras_to_total_assets` | X11 | (gross profit + extraordinary items + financial expenses) / total assets |
| `gross_profit_to_st_liabilities` | X12 | gross profit / short-term liabilities |
| `gross_profit_plus_depr_to_sales` | X13 | (gross profit + depreciation) / sales |
| `gross_profit_plus_interest_to_ta` | X14 | (gross profit + interest) / total assets |
| `tl_to_gp_plus_depr_days` | X15 | (total liabilities * 365) / (gross profit + depreciation) |
| `gp_plus_depr_to_total_liabilities` | X16 | (gross profit + depreciation) / total liabilities |
| `total_assets_to_total_liabilities` | X17 | total assets / total liabilities |
| `gross_profit_to_total_assets` | X18 | gross profit / total assets |
| `gross_profit_margin` | X19 | gross profit / sales |
| `inventory_days_of_sales` | X20 | (inventory * 365) / sales |
| `sales_growth` | X21 | sales(n) / sales(n-1) |
| `operating_profit_to_total_assets` | X22 | profit on operating activities / total assets |
| `net_profit_margin` | X23 | net profit / sales |
| `gross_profit_3yr_to_total_assets` | X24 | gross profit (in 3 years) / total assets |
| `equity_minus_share_capital_to_ta` | X25 | (equity - share capital) / total assets |
| `net_profit_plus_depr_to_tl` | X26 | (net profit + depreciation) / total liabilities |
| `op_profit_to_fin_expenses` | X27 | profit on operating activities / financial expenses |
| `working_capital_to_fixed_assets` | X28 | working capital / fixed assets |
| `log_total_assets` | X29 | logarithm of total assets |
| `tl_minus_cash_to_sales` | X30 | (total liabilities - cash) / sales |
| `gp_plus_interest_to_sales` | X31 | (gross profit + interest) / sales |
| `cl_to_cogs_days` | X32 | (current liabilities * 365) / cost of products sold |
| `opex_to_st_liabilities` | X33 | operating expenses / short-term liabilities |
| `opex_to_total_liabilities` | X34 | operating expenses / total liabilities |
| `profit_on_sales_to_ta` | X35 | profit on sales / total assets |
| `total_sales_to_ta` | X36 | total sales / total assets |
| `ca_minus_inv_to_lt_liabilities` | X37 | (current assets - inventories) / long-term liabilities |
| `constant_capital_to_ta` | X38 | constant capital / total assets |
| `profit_on_sales_margin` | X39 | profit on sales / sales |
| `ca_minus_inv_rec_to_stl` | X40 | (current assets - inventory - receivables) / short-term liabilities |
| `tl_to_annualized_op_profit_plus_depr` | X41 | total liabilities / ((profit on operating activities + depreciation) * (12/365)) |
| `operating_profit_margin` | X42 | profit on operating activities / sales |
| `receivables_and_inventory_turnover_days` | X43 | rotation receivables + inventory turnover in days |
| `receivables_days` | X44 | (receivables * 365) / sales |
| `net_profit_to_inventory` | X45 | net profit / inventory |
| `ca_minus_inv_to_stl` | X46 | (current assets - inventory) / short-term liabilities |
| `inventory_to_cogs_days` | X47 | (inventory * 365) / cost of products sold |
| `ebitda_to_total_assets` | X48 | EBITDA / total assets |
| `ebitda_margin` | X49 | EBITDA / sales |
| `ca_to_total_liabilities` | X50 | current assets / total liabilities |
| `stl_to_total_assets` | X51 | short-term liabilities / total assets |
| `stl_to_cogs_days` | X52 | (short-term liabilities * 365) / cost of products sold |
| `equity_to_fixed_assets` | X53 | equity / fixed assets |
| `constant_capital_to_fixed_assets` | X54 | constant capital / fixed assets |
| `working_capital` | X55 | working capital |
| `gross_margin` | X56 | (sales - cost of products sold) / sales |
| `quick_liquidity_ratio` | X57 | (current assets - inventory - short-term liabilities) / (sales - gross profit - depreciation) |
| `total_costs_to_sales` | X58 | total costs / total sales |
| `ltl_to_equity` | X59 | long-term liabilities / equity |
| `inventory_turnover` | X60 | sales / inventory |
| `receivables_turnover` | X61 | sales / receivables |
| `stl_to_sales_days` | X62 | (short-term liabilities * 365) / sales |
| `sales_to_stl` | X63 | sales / short-term liabilities |
| `sales_to_fixed_assets` | X64 | sales / fixed assets |
| `class` | — | 1 = bankrupt within the horizon of that file, 0 = still operating |

## Notes for modeling

- The five files share the same 64 features but different horizons and (partly different) company samples — do not concatenate them unless you add a `horizon` column and treat it as part of the task.
- All files are single-period snapshots: there is no fiscal-year column in the released ARFFs, so out-of-time validation is not possible on this dataset alone. Use stratified splits (e.g. 70/15/15) or k-fold with repeated stratification.
- Class imbalance ≈ 3–9%: report PR-AUC alongside ROC-AUC and calibrate thresholds on a validation set rather than 0.5.
- Suggested citation for a thesis: see the header above.