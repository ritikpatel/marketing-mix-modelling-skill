# 📊 Marketing Mix Modelling (MMM) Skill

> An AI-powered, end-to-end **Marketing Mix Modelling pipeline** - Drop in your media spend data and get a fully interactive HTML report with channel ROI, sales attribution, diminishing returns curves, and optimal budget recommendations — all generated automatically.

---

## What is Marketing Mix Modelling?

Marketing Mix Modelling (MMM) is a statistical technique used by marketers and analysts to measure the incremental impact of each advertising channel on business outcomes (typically sales or revenue). It helps answer questions like:

- Which channel is driving the most sales?
- What is the ROI of my TV vs. digital vs. search spend?
- Where should I reallocate budget to maximise revenue?
- Am I hitting diminishing returns on any channel?

MMM uses historical time-series data — media spend alongside sales — to fit regression models that decompose sales into baseline (non-media) and channel-specific contributions. Advanced techniques like **adstock transformation** (capturing carryover effects of advertising) and **saturation curves** (modelling diminishing returns) are applied to make the model realistic and actionable.

---

## What This Skill Does

This skill automates the entire MMM workflow inside Claude, from raw data ingestion through to a boardroom-ready interactive HTML report. It runs 9 sequential pipeline stages, exports downloadable files after each one, and produces a fully self-contained dashboard with live budget sliders and auto-optimization.

**Key capabilities:**

- Accepts CSV, Excel (`.xlsx`), or Parquet files — or generates realistic synthetic data if none is provided
- Applies adstock and Hill saturation transforms per channel
- Fits and compares three regression model types automatically
- Selects the best model based on Adjusted R² and RMSE
- Computes per-channel ROI, contribution, and attribution percentages
- Optimises budget allocation under a user-defined spend constraint
- Produces an interactive HTML report with charts, KPI cards, sliders, and auto-generated business commentary
- Exports intermediate CSVs and JSONs at every pipeline stage for full auditability

---

## How to Trigger This Skill

Simply ask Claude any of the following — no special syntax required:

```
"Run a marketing mix model on my spend data"
"What is the ROI of my marketing channels?"
"Analyse my ad spend and show me channel contributions"
"Which channel is driving the most sales?"
"Recommend an optimal budget allocation for my media mix"
"Show me diminishing returns across my channels"
"I want to do an MMM analysis"
"Run adstock modelling on this dataset"
```

Attach a CSV, Excel, or Parquet file when prompted, or ask Claude to generate synthetic data to explore the skill immediately.

---

## Input Requirements

### Dataset Format

Your dataset must be a **weekly time series** in CSV, Excel (`.xlsx`), or Parquet format with the following columns:

| Column | Type | Rules |
|---|---|---|
| `date` | Date / string | Continuous, weekly intervals (7-day gaps expected) |
| `sales` | Numeric | Must be ≥ 0 with no null values |
| `<channel>_spend` | Numeric | One column per channel (e.g. `tv_spend`, `digital_spend`) |

**Example valid columns:** `date`, `sales`, `tv_spend`, `digital_spend`, `search_spend`, `social_spend`

**Minimum viable dataset:** 1 spend channel + `date` + `sales`. At least ~52 rows (1 year of weekly data) is recommended for reliable results.

### Optional Configuration Parameters

These can be passed verbally when asking Claude to run the analysis:

| Parameter | Default | Valid Range | Description |
|---|---|---|---|
| `decay` | `0.5` | `[0, 1]` | Adstock decay rate — how quickly advertising effects fade. `0` = no carryover, `1` = full carryover. |
| `alpha` | `1.2` | `> 0` | Hill saturation exponent — controls the steepness of the diminishing returns curve. Higher values = sharper saturation. |
| `gamma` | `0.5` | `> 0` | Hill saturation scaling — the spend level at which ~50% of maximum effect is reached. |
| `budget_constraint` | Sum of all channel spends | Any positive number | Total budget cap used in the optimization stage. |

### Synthetic Data Fallback

If no dataset is provided, Claude will generate a realistic 104-week synthetic dataset.
The synthetic dataset includes:
- Known channel coefficients (ground truth useful for validation)
- Realistic weekly seasonality patterns
- Random noise to simulate real-world variability
- 4 default channels: TV, digital, search, social

---

## Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    MMM SKILL PIPELINE                       │
├────┬────────────────────────────────────────────────────────┤
│ 1  │ Data Input / Synthetic Generation                      │
│ 2  │ Data Validation & Profiling                           │
│ 3  │ Feature Engineering (Adstock + Saturation)            │
│ 4  │ Modelling & Analysis (3 model types)                  │
│ 5  │ Model Validation & Selection                          │
│ 6  │ Insight Generation (ROI, Attribution, Contribution)   │
│ 7  │ Budget Reallocation Recommendations                   │
│ 8  │ Interactive HTML Report Generation                    │
│ 9  │ Structured Error Handling                             │
└────┴────────────────────────────────────────────────────────┘
```

Each stage exports downloadable intermediate files so you can audit, inspect, or use any step's outputs independently.

---

### Feature Engineering

Two transformations are applied to each channel before regression:

#### Adstock Transformation (Carryover Effect)

Advertising effects don't stop the moment a campaign ends — they linger. Adstock models this memory effect:

```
adstock_c[0] = spend_c[0]
adstock_c[t] = spend_c[t] + decay × adstock_c[t-1]
```

- A `decay` of `0.0` means no carryover — each week's effect is fully independent.
- A `decay` of `0.9` means advertising from previous weeks still contributes strongly to current sales.
- Default: `0.5` (moderate carryover — effect halves each week).

#### Saturation Transformation — Hill Function (Diminishing Returns)

Spending more doesn't always yield proportionally more sales. The Hill function models this saturation effect:

```
saturation_c = (adstock_c ^ alpha) / (adstock_c ^ alpha + gamma ^ alpha)
```

- `alpha` controls the **shape** of the curve — higher values create a sharper S-curve onset.
- `gamma` controls the **inflection point** — the spend level at which ~50% of maximum effect is achieved.
- The output is bounded between 0 and 1, representing the fraction of maximum achievable impact.

---

### Modelling & Analysis

Three regression model types are fitted and compared:

#### Model 1: Linear Regression

```
sales = β0 + Σ βi × spend_i + ε
```

A simple additive baseline. Assumes a linear relationship between spend and sales. Highly interpretable but may miss non-linear effects inherent in advertising data.

#### Model 2: Log-Log Regression

```
log(sales) = β0 + Σ βi × log(spend_i) + ε
```

Log-transforms both the dependent and independent variables. Coefficients become **elasticities** — a 1% increase in TV spend leads to a `β_tv`% increase in sales. Well-suited when spend and sales follow power-law relationships.

#### Model 3: Adstock + Saturation Regression

```
sales = β0 + Σ βi × saturation_i + ε
```

The most realistic model for media mix. Uses pre-transformed saturation features, capturing both carryover (adstock) and diminishing returns (Hill function). Preferred when sufficient data is available.

#### Validation Constraints Applied to All Models

- All channel coefficients βi must be **≥ 0** — spend cannot negatively contribute to sales by definition
- Model must converge successfully within solver limits

---

### Insight Generation & ROI

Once the best model is selected, three key metrics are computed per channel:

#### Channel Contribution

```
contribution_i = βi × feature_i
```
The portion of total sales attributable to each channel, derived from the model coefficients and transformed feature values.

#### ROI per Channel

```
ROI_i = contribution_i / spend_i
```
The revenue return per unit of spend. A ROI of `3.5` means every £1 (or $1) spent on that channel generated £3.50 in sales.

#### Attribution Percentage

```
% attribution_i = (contribution_i / Σ contribution_i) × 100
```

Each channel's share of total media-driven sales.

> These outputs are piped directly into the HTML report to power KPI cards, bar charts, and executive summary auto-generation.

---

### Budget Reallocation

The optimizer maximizes predicted sales subject to a total budget constraint:

```
Maximize: Σ βi × saturation_i(x_i)
Subject to: Σ x_i ≤ budget_constraint,  x_i ≥ 0  ∀ i
```

Recommendations include:

- **Recommended spend per channel** — optimal allocation under the budget constraint
- **Expected incremental sales** — projected uplift vs. current allocation
- **Percentage change** — how much each channel's budget shifts vs. current

> The interactive HTML report allows users to simulate custom allocations using sliders, with KPIs and charts updating in real time. An "Auto-Optimize" button triggers the model's recommendation instantly.

---

### Report Generation

A fully self-contained interactive HTML report is generated from all pipeline outputs. No server is required — the report runs entirely in the browser.

**Report sections:**

| Section | Content |
|---|---|
| Executive Summary | Key insights, top-performing channel, total media-driven sales, best ROI |
| Data Quality Summary | Detected issues: nulls, outliers, duplicates, date gaps |
| Methodology | Adstock and saturation formulas, transformation parameters used |
| Model Comparison | R², Adjusted R², RMSE for all three models with selected model highlighted |
| Channel Contribution & ROI | Bar charts, attribution table, ROI ranking |
| Budget Recommendations | Interactive sliders, auto-optimizer, incremental sales projections |
| Business Interpretation | Auto-generated commentary based on model outputs |
| Limitations & Assumptions | Model constraints, data assumptions, reproducibility notes |
| Data Appendix | Raw input dataset and transformed feature matrix |

**Charts included in the report:**

- Total sales & per-channel KPI cards
- Sales contribution by channel (stacked bar / waterfall)
- Channel ROI comparison (horizontal bar chart)
- Diminishing returns curves per channel (Hill function visualised)
- Budget allocation: current vs. recommended (grouped bar)
- Auto-optimization output with projected incremental sales

---