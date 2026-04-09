#!/usr/bin/env python3
"""
run_models.py
Run Linear, Log-Log, and Adstock-Saturation regressions for MMM
and save model coefficients (beta), Alpha/Gamma, and diagnostics.

Outputs:
- model_results.json: stores channel beta, alpha, gamma, r_squared, etc.
"""

import pandas as pd
import numpy as np
import json
import argparse
import statsmodels.api as sm
from pathlib import Path

def adstock(series, decay):
    """Apply adstock transformation"""
    result = [series[0]]
    for t in range(1, len(series)):
        result.append(series[t] + decay * result[-1])
    return np.array(result)

def hill(series, alpha, gamma):
    """Apply Hill saturation function"""
    return (series ** alpha) / (series ** alpha + gamma ** alpha)

def run_models(input_file, models, output_file, decay=0.5, alpha=1.2, gamma=0.5):
    df = pd.read_csv(input_file)
    y = df['sales'].values
    channel_cols = [c for c in df.columns if c not in ['date', 'sales']]

    results = {}
    beta_values = {}
    
    # Prepare transformed columns for adstock+saturation
    for c in channel_cols:
        df[f"{c}_adstock"] = adstock(df[c].values, decay)
        df[f"{c}_saturation"] = hill(df[f"{c}_adstock"].values, alpha, gamma)

    for model_type in models.split(","):
        if model_type == "linear":
            X = df[[f"{c}_adstock" for c in channel_cols]]
            X = sm.add_constant(X)
            reg = sm.OLS(y, X).fit()
            beta_values = {c: reg.params[f"{c}_adstock"] for c in channel_cols}
        elif model_type == "log_log":
            X = np.log(df[[f"{c}_adstock" for c in channel_cols]] + 1)
            X = sm.add_constant(X)
            reg = sm.OLS(np.log(y + 1), X).fit()
            beta_values = {c: reg.params[f"{c}_adstock"] for c in channel_cols}
        elif model_type == "adstock":
            X = df[[f"{c}_saturation" for c in channel_cols]]
            X = sm.add_constant(X)
            reg = sm.OLS(y, X).fit()
            beta_values = {c: reg.params[f"{c}_saturation"] for c in channel_cols}
        else:
            continue

        results[model_type] = {
            "params": reg.params.to_dict(),
            "r_squared": reg.rsquared,
            "adj_r_squared": reg.rsquared_adj,
            "rmse": np.sqrt(reg.mse_resid),
        }

    # Save results including beta, alpha, gamma for HTML report
    output = {
        "channels": channel_cols,
        "beta": [beta_values[c] for c in channel_cols],
        "alpha": [alpha] * len(channel_cols),
        "gamma": [gamma] * len(channel_cols),
        "model_summary": results
    }

    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w") as f:
        json.dump(output, f, indent=4)

    print(f"Model results saved to {output_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run MMM models and save results")
    parser.add_argument("--input", required=True, help="Input CSV with sales and channel data")
    parser.add_argument("--models", default="linear,log_log,adstock",
                        help="Comma-separated models to run")
    parser.add_argument("--output", required=True, help="Output JSON file for model results")
    parser.add_argument("--decay", type=float, default=0.5, help="Adstock decay")
    parser.add_argument("--alpha", type=float, default=1.2, help="Hill function alpha")
    parser.add_argument("--gamma", type=float, default=0.5, help="Hill function gamma")

    args = parser.parse_args()
    run_models(args.input, args.models, args.output, args.decay, args.alpha, args.gamma)