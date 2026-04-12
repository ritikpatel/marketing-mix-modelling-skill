---
name: marketing-mix-modelling
description: "Estimate marketing channel contributions to sales, compute ROI, and recommend optimal budget allocation using Marketing Mix Modelling. Trigger when the user asks about marketing performance, channel ROI, diminishing returns, adstock transformation, or optimal media budget. Uses CSV/Excel/Parquet inputs or synthetic data if no real dataset is provided. Outputs a professional HTML report with charts and recommendations."
---

# Marketing Mix Modelling Skill

This skill runs an end-to-end **Marketing Mix Modelling (MMM) pipeline** covering all required analytics stages:

1. Data Validation & Profiling  
2. Data Preparation & Feature Engineering (Adstock + Saturation)  
3. Modelling & Analysis  
4. Model/Result Validation  
5. Insight Generation & Interpretation (ROI & Attribution)  
6. Budget Reallocation Recommendations  
7. Report Generation  
8. Error Handling  

---

## Step 1: Gather Inputs

### Required Information from User

1. Dataset — CSV, Excel, or Parquet file with at least:
   - `date` (continuous time series)  
   - `sales` (≥0, no nulls)  
   - Channel spend columns (e.g., `tv_spend`, `digital_spend`, `search_spend`, `social_spend`)  

2. Marketing channels to analyse — list of channel column names  

3. Optional parameters:
   - `decay` — Adstock decay rate [0,1], default 0.5  
   - `alpha` — Saturation curve exponent >0, default 1.2  
   - `gamma` — Saturation curve scaling >0, default 0.5  
   - `budget_constraint` — Total budget for optimization, default = sum of spends  

### Synthetic Data (Fallback)

If no dataset is provided:

```bash
python scripts/generate_synthetic_data.py \
  --output data/synthetic_mmm.csv \
  --n_periods 104 \
  --channels tv,digital,search,social \
  --seed 42
``` 

Generates a realistic time series with sales based on known channel coefficients, noise, and seasonality.

### Present intermediate outputs after this step:
Copy files to /mnt/user-data/outputs/ and use present_files to surface:
- `outputs/intermediate/01_raw_spends.csv`
- `outputs/intermediate/01_channel_params.json`
- `outputs/intermediate/01_contribution_summary.csv`
- `outputs/intermediate/01_generation_log.txt`

---

## Step 2: Data Validation & Profiling

### Run the validation script

```bash
python scripts/validate_data.py \
  --input data/input.csv \
  --output outputs/data_profile.json
```
  
### Validation Checks

- Required columns exist (`date`, `sales`, channel spends)  
- `sales` ≥ 0 and no nulls  
- Channel spends ≥ 0  
- Nulls < 30% per column  
- Dates are continuous (weekly intervals; expected 7-day gaps) 
- Detect duplicates and outliers (Z-score > 3)  

### Outputs

- `outputs/data_profile.json` – structured summary of the dataset  
- `outputs/data_quality_report.md` – human-readable report with warnings and issues

### Present intermediate outputs after this step:
Copy files to /mnt/user-data/outputs/ and use present_files to surface:
- `outputs/intermediate/02_column_stats.csv`
- `outputs/intermediate/02_null_analysis.csv`
- `outputs/intermediate/02_outlier_flags.csv`
- `outputs/intermediate/02_date_gaps.csv`
- `outputs/data_profile.json`
- `outputs/data_quality_report.md`

---

## Step 3: Data Preparation & Feature Engineering

Run the feature engineering script:

```bash
python scripts/feature_engineering.py \
  --input data/input.csv \
  --output data/transformed_features.csv \
  --channels tv,digital,search,social \
  --decay 0.5 \
  --alpha 1.2 \
  --gamma 0.5
```
  
### Transformations

#### 1. Adstock

For each channel `c`:

```text
adstock_c[0] = spend_c[0]
adstock_c[t] = spend_c[t] + decay × adstock_c[t-1]
```

#### 2. Saturation (Hill function)
saturation_c = (adstock_c^alpha) / (adstock_c^alpha + gamma^alpha)

### Output Columns

- `date`  
- `sales`  
- `<channel>_adstock` (e.g., `tv_adstock`)  
- `<channel>_saturation` (e.g., `tv_saturation`)

### Present intermediate outputs after this step:
Copy files to /mnt/user-data/outputs/ and use present_files to surface:
- `outputs/intermediate/03_adstock_features.csv`
- `outputs/intermediate/03_saturation_features.csv`
- `outputs/intermediate/03_transformation_stats.csv`
- `outputs/intermediate/03_feature_engineering_log.txt`
- `data/transformed_features.csv`

---

## Step 4: Modelling & Analysis

Run the modelling script:

```bash
python scripts/run_models.py \
  --input data/transformed_features.csv \
  --models linear,log_log,adstock \
  --output outputs/model_results.json \
  --seed 42
```
  
### Models

#### 1. Linear Regression

```text
sales = β0 + Σ βi × spend_i + ε
```

#### 2. Log-Log Regression
```text
log(sales) ~ log(spend_i)
```

#### 3. Adstock + Saturation Regression
```text
sales = β0 + Σ βi × saturation_i + ε
```

### Validation Checks
- Coefficients βi ≥ 0
- Model converged successfully

### Output
- `outputs/model_results.json` – contains model coefficients, fitted values, and summary statistics

**Note**: Real coefficients and Hill parameters are extracted and used in the interactive HTML report for diminishing returns curves and ROI simulations.

### Present intermediate outputs after this step:
Copy files to /mnt/user-data/outputs/ and use present_files to surface:
- `outputs/intermediate/04_fitted_values.csv`
- `outputs/intermediate/04_residuals.csv`
- `outputs/intermediate/04_coefficients.csv`
- `outputs/intermediate/04_model_comparison.csv`
- `outputs/intermediate/04_vif_scores.csv`
- `outputs/intermediate/04_selected_model.json`
- `outputs/model_results.json`

---

## Step 5: Model/Result Validation

### Validation Metrics

Compute the following metrics for each model:

- **R²** – coefficient of determination  
- **Adjusted R²** – accounts for number of predictors  
- **RMSE** – root mean squared error  
- **Variance Inflation Factor (VIF)** – detect multicollinearity

### Model Selection Criteria

- Choose the model with the **highest Adjusted R²**  
- Prefer the model with the **lowest RMSE**  
- Ensure all coefficients βi ≥ 0

### Outputs

- `outputs/model_comparison.json` – comparison of all model metrics  
- `outputs/selected_model.json` – the chosen model with coefficients and fitted values

---

## Step 6: Insight Generation & Interpretation

### Compute Channel Contribution

For each channel `i`:

```text id="channel_contribution"
contribution_i = βi × feature_i
```

## Compute ROI per Channel

ROI_i = contribution_i / spend_i

## Compute Attribution

% contribution_i = contribution_i / total contribution

## Outputs
- `outputs/insights.json` – contains:
                        - Channel contributions
                        - ROI per channel
                        - Percentage attribution for each channel
  
**Note**: These outputs feed directly into the HTML report to generate KPI cards, charts, and executive summaries automatically.

---

## Step 7: Budget Reallocation Recommendations

Run the optimization to maximize predicted sales under a budget constraint.

### Compute Optimal Budget Allocation

- Maximize predicted sales given `budget_constraint`  
- Suggest reallocation across channels based on model coefficients and ROI  
- Show incremental sales per additional spend for each channel  

### Outputs

- `outputs/budget_reallocation.csv` – contains:
  - Recommended spend per channel  
  - Expected incremental sales  
  - Percentage change from current allocation

**Note**: The interactive HTML dashboard allows dynamic simulation via sliders, updates KPI and contribution charts in real-time, and includes an auto-optimizer to suggest the optimal allocation.

---

## Step 8: Report Generation

Run the report generation script:

```bash
python scripts/generate_report.py \
  --input outputs/ \
  --template templates/report_template.html \
  --output outputs/MMM_Report.html
```
  
## Report Sections
- **Executive Summary** – key insights, top channels, total sales, best ROI
- **Data Quality Summary** – based on detected issues (nulls >30%, negative values, duplicates, outliers)
- **Methodology & Feature Engineering** – adstock & saturation formulas, transformations
- **Model Comparison** – metrics, selected model, R², RMSE
- **Channel Contribution & ROI** – charts, tables, attribution percentages
- **Budget Recommendations** – interactive sliders, auto-optimization, incremental sales
- **Business Interpretation** – automatic commentary based on model outputs
- **Limitations & Assumptions** – edge cases, model assumptions, reproducibility
- **Data Appendix** – input dataset and transformed features
  
## Charts:

- Total sales & top channel KPIs
- Sales contribution by channel
- Channel ROI
- Diminishing returns curves (per channel)
- Budget allocation & auto-optimization

## Presentation: 
Use present_files to display:
/mnt/user-data/outputs/MMM_Report.html

---

## Step 9: Error Handling

The skill returns structured JSON errors if something fails during any stage.

### Example Error JSON

```json
{
  "stage": "feature_engineering",
  "error": "Decay parameter out of range",
  "fix": "Provide decay between 0 and 1"
}
```

## Notes
Each error includes:
- "stage" – which step failed
- "error" – description of the issue
- "fix" – suggested user action to correct it

---

## Important Notes

### Intermediate Outputs

After each script runs, Claude must copy all intermediate files from `outputs/intermediate/` to `/mnt/user-data/outputs/` and call `present_files` on them so the user can download them. The file list for each step is specified in the "Present intermediate outputs after this step" section above. Only present files that actually exist on disk — skip any that were not generated due to edge cases (e.g., no outliers detected means `02_outlier_flags.csv` may be empty but should still be presented).

### Data Quality

- Warn if missing/null data, insufficient time periods, or extreme outliers.  
- Validation thresholds are deterministic (e.g., nulls <30%, Z-score >3 for outliers).  

### Dynamic HTML

- All executive summaries, recommendations, and business interpretation sections are automatically generated from model outputs; no manual edits required.  

### Edge Cases

- Only 1 channel → model still fits, attribution is trivial.  
- Zero variance in a channel → exclude from regression.  

### Reproducibility

- Random seed = 42  
- Identical inputs produce identical outputs across runs
