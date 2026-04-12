#!/usr/bin/env python3
"""
run_models.py
Run Linear, Log-Log, and Adstock-Saturation regressions for MMM.

INTERMEDIATE OUTPUTS SAVED:
  outputs/intermediate/04_fitted_values.csv       – actual vs fitted sales per model
  outputs/intermediate/04_residuals.csv           – residuals per model
  outputs/intermediate/04_coefficients.csv        – coefficients per model per channel
  outputs/intermediate/04_model_comparison.csv    – R², adj-R², RMSE side-by-side
  outputs/intermediate/04_vif_scores.csv          – Variance Inflation Factors
  outputs/intermediate/04_selected_model.json     – the winning model (highest adj-R²)
  outputs/model_results.json                      – full results JSON (existing output)
"""

import pandas as pd
import numpy as np
import json
import argparse
from pathlib import Path
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor


def adstock(series, decay):
    result = [series[0]]
    for t in range(1, len(series)):
        result.append(series[t] + decay * result[-1])
    return np.array(result)


def hill(series, alpha, gamma):
    return (series ** alpha) / (series ** alpha + gamma ** alpha)


def compute_vif(X_df):
    """Compute VIF for each feature column."""
    vif_data = []
    for i, col in enumerate(X_df.columns):
        try:
            vif_val = variance_inflation_factor(X_df.values, i)
        except Exception:
            vif_val = np.nan
        vif_data.append({'feature': col, 'vif': round(vif_val, 4)})
    return pd.DataFrame(vif_data)


def run_models(
    input_file: str,
    models: str,
    output_file: str,
    decay: float = 0.5,
    alpha: float = 1.2,
    gamma: float = 0.5,
    seed: int = 42,
    intermediate_dir: str = "outputs/intermediate"
):
    np.random.seed(seed)
    inter = Path(intermediate_dir)
    inter.mkdir(parents=True, exist_ok=True)
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_file)
    y = df['sales'].values
    channel_cols = [c for c in df.columns if c not in ['date', 'sales']]

    # Pre-compute adstock & saturation
    for c in channel_cols:
        df[f"{c}_adstock"] = adstock(df[c].values, decay)
        df[f"{c}_saturation"] = hill(df[f"{c}_adstock"].values, alpha, gamma)

    model_list = models.split(",")
    results = {}
    beta_values = {}

    # Containers for intermediate outputs
    fitted_records = []
    residual_records = []
    coeff_records = []
    comparison_records = []
    vif_records = []

    for model_type in model_list:
        print(f"\n[Model: {model_type}]")

        if model_type == "linear":
            X = df[[f"{c}_adstock" for c in channel_cols]]
            X_sm = sm.add_constant(X)
            reg = sm.OLS(y, X_sm).fit()
            beta_values = {c: reg.params[f"{c}_adstock"] for c in channel_cols}
            feat_key = "_adstock"

        elif model_type == "log_log":
            X = np.log(df[[f"{c}_adstock" for c in channel_cols]] + 1)
            X_sm = sm.add_constant(X)
            reg = sm.OLS(np.log(y + 1), X_sm).fit()
            beta_values = {c: reg.params[f"{c}_adstock"] for c in channel_cols}
            feat_key = "_adstock"

        elif model_type == "adstock":
            X = df[[f"{c}_saturation" for c in channel_cols]]
            X_sm = sm.add_constant(X)
            reg = sm.OLS(y, X_sm).fit()
            beta_values = {c: reg.params[f"{c}_saturation"] for c in channel_cols}
            feat_key = "_saturation"

        else:
            print(f"  Unknown model type '{model_type}', skipping.")
            continue

        rmse = float(np.sqrt(reg.mse_resid))
        r2 = float(reg.rsquared)
        adj_r2 = float(reg.rsquared_adj)

        print(f"  R²={r2:.4f}, Adj-R²={adj_r2:.4f}, RMSE={rmse:.2f}")

        # ── Fitted values & residuals ──────────────────────────────────────────
        fitted = reg.fittedvalues
        residuals = reg.resid
        for i, (f_val, r_val) in enumerate(zip(fitted, residuals)):
            fitted_records.append({
                'period': i, 'date': df['date'].iloc[i] if 'date' in df.columns else i,
                'actual_sales': float(y[i]),
                'model': model_type,
                'fitted_sales': round(float(f_val), 2)
            })
            residual_records.append({
                'period': i, 'date': df['date'].iloc[i] if 'date' in df.columns else i,
                'model': model_type,
                'residual': round(float(r_val), 4)
            })

        # ── Coefficients ───────────────────────────────────────────────────────
        for param_name, param_val in reg.params.items():
            coeff_records.append({
                'model': model_type,
                'parameter': param_name,
                'coefficient': round(float(param_val), 6),
                'std_err': round(float(reg.bse[param_name]), 6),
                'p_value': round(float(reg.pvalues[param_name]), 6),
                'significant_95pct': reg.pvalues[param_name] < 0.05
            })
            print(f"  {param_name}: β={param_val:.4f} (p={reg.pvalues[param_name]:.4f})")

        # ── Model comparison row ───────────────────────────────────────────────
        comparison_records.append({
            'model': model_type,
            'r_squared': round(r2, 4),
            'adj_r_squared': round(adj_r2, 4),
            'rmse': round(rmse, 2),
            'aic': round(float(reg.aic), 2),
            'bic': round(float(reg.bic), 2),
            'n_obs': int(reg.nobs),
            'df_resid': int(reg.df_resid)
        })

        # ── VIF ────────────────────────────────────────────────────────────────
        X_for_vif = X_sm.drop(columns=['const'], errors='ignore')
        vif_df = compute_vif(X_for_vif)
        vif_df['model'] = model_type
        vif_records.append(vif_df)

        # ── Store full result ──────────────────────────────────────────────────
        results[model_type] = {
            "params": {k: float(v) for k, v in reg.params.items()},
            "r_squared": r2,
            "adj_r_squared": adj_r2,
            "rmse": rmse,
        }

    # ── Save intermediate: fitted values ──────────────────────────────────────
    fitted_path = inter / "04_fitted_values.csv"
    pd.DataFrame(fitted_records).to_csv(fitted_path, index=False)
    print(f"\n[Saved] Fitted values → {fitted_path}")

    # ── Save intermediate: residuals ──────────────────────────────────────────
    residuals_path = inter / "04_residuals.csv"
    pd.DataFrame(residual_records).to_csv(residuals_path, index=False)
    print(f"[Saved] Residuals → {residuals_path}")

    # ── Save intermediate: coefficients ───────────────────────────────────────
    coeff_path = inter / "04_coefficients.csv"
    pd.DataFrame(coeff_records).to_csv(coeff_path, index=False)
    print(f"[Saved] Coefficients → {coeff_path}")

    # ── Save intermediate: model comparison ───────────────────────────────────
    comparison_path = inter / "04_model_comparison.csv"
    comparison_df = pd.DataFrame(comparison_records).sort_values('adj_r_squared', ascending=False)
    comparison_df.to_csv(comparison_path, index=False)
    print(f"[Saved] Model comparison → {comparison_path}")
    print("\nModel comparison:")
    print(comparison_df.to_string(index=False))

    # ── Save intermediate: VIF ─────────────────────────────────────────────────
    if vif_records:
        vif_all = pd.concat(vif_records, ignore_index=True)
        vif_path = inter / "04_vif_scores.csv"
        vif_all.to_csv(vif_path, index=False)
        print(f"[Saved] VIF scores → {vif_path}")

    # ── Select best model ──────────────────────────────────────────────────────
    best_model_name = comparison_df.iloc[0]['model']
    best_betas = {}
    for row in coeff_records:
        if row['model'] == best_model_name and row['parameter'] != 'const':
            chan = row['parameter'].replace('_adstock', '').replace('_saturation', '')
            best_betas[chan] = row['coefficient']

    selected_model = {
        "selected_model": best_model_name,
        "reason": "Highest adjusted R²",
        "adj_r_squared": comparison_df.iloc[0]['adj_r_squared'],
        "rmse": comparison_df.iloc[0]['rmse'],
        "betas": best_betas
    }
    selected_path = inter / "04_selected_model.json"
    with open(selected_path, 'w') as f:
        json.dump(selected_model, f, indent=4)
    print(f"\n[Saved] Selected model → {selected_path}")
    print(f"  Best model: {best_model_name} (Adj-R²={comparison_df.iloc[0]['adj_r_squared']:.4f})")

    # ── Save main output JSON ──────────────────────────────────────────────────
    output = {
        "channels": channel_cols,
        "beta": [beta_values.get(c, 0) for c in channel_cols],
        "alpha": [alpha] * len(channel_cols),
        "gamma": [gamma] * len(channel_cols),
        "model_summary": results
    }
    with open(output_file, "w") as f:
        json.dump(output, f, indent=4)
    print(f"[Saved] Model results → {output_file}")

    print("\n=== Intermediate outputs saved ===")
    print(f"  {fitted_path}")
    print(f"  {residuals_path}")
    print(f"  {coeff_path}")
    print(f"  {comparison_path}")
    if vif_records:
        print(f"  {vif_path}")
    print(f"  {selected_path}")
    print(f"  {output_file}  ← model_results.json (main output)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run MMM models and save results")
    parser.add_argument("--input", required=True)
    parser.add_argument("--models", default="linear,log_log,adstock")
    parser.add_argument("--output", required=True)
    parser.add_argument("--decay", type=float, default=0.5)
    parser.add_argument("--alpha", type=float, default=1.2)
    parser.add_argument("--gamma", type=float, default=0.5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--intermediate_dir", default="outputs/intermediate")

    args = parser.parse_args()
    run_models(
        args.input, args.models, args.output,
        args.decay, args.alpha, args.gamma,
        args.seed, args.intermediate_dir
    )
