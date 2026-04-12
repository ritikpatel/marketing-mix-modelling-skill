#!/usr/bin/env python3
"""
feature_engineering.py
Compute Adstock and Saturation features for Marketing Mix Modelling.

INTERMEDIATE OUTPUTS SAVED:
  outputs/intermediate/03_adstock_features.csv    – adstock-transformed values per channel
  outputs/intermediate/03_saturation_features.csv – Hill-saturation values per channel
  outputs/intermediate/03_transformation_stats.csv– summary stats for each transform step
  outputs/intermediate/03_feature_engineering_log.txt – step-by-step log
  data/transformed_features.csv                  – final transformed feature set (main output)
"""

import pandas as pd
import numpy as np
import sys
import argparse
from pathlib import Path


def adstock(series, decay):
    result = [series.iloc[0]]
    for i in range(1, len(series)):
        result.append(series.iloc[i] + decay * result[-1])
    return pd.Series(result, index=series.index)


def hill_saturation(series, alpha, gamma):
    return (series ** alpha) / (series ** alpha + gamma ** alpha)


def feature_engineering(
    input_file: str,
    output_file: str,
    channels: list,
    decay: float = 0.5,
    alpha: float = 1.2,
    gamma: float = 0.5,
    intermediate_dir: str = "outputs/intermediate"
):
    inter = Path(intermediate_dir)
    inter.mkdir(parents=True, exist_ok=True)
    log_lines = []

    def log(msg):
        print(msg)
        log_lines.append(msg)

    log("=== Feature Engineering Log ===")
    log(f"Input: {input_file}")
    log(f"Channels: {channels}")
    log(f"Parameters: decay={decay}, alpha={alpha}, gamma={gamma}\n")

    # ── Load data ──────────────────────────────────────────────────────────────
    df = pd.read_csv(input_file) if input_file.endswith('.csv') else pd.read_excel(input_file)
    log(f"[Step 1] Loaded {len(df)} rows from {input_file}")

    # ── Adstock transformation ─────────────────────────────────────────────────
    adstock_df = df[['date']].copy()
    log("\n[Step 2] Applying adstock transformation...")
    for c in channels:
        col = f"{c}_adstock"
        df[col] = adstock(df[c], decay)
        adstock_df[col] = df[col]
        log(f"  {c} → {col}: mean={df[col].mean():.2f}, max={df[col].max():.2f}")

    adstock_path = inter / "03_adstock_features.csv"
    adstock_df.to_csv(adstock_path, index=False)
    log(f"\n  Adstock features saved → {adstock_path}")

    # ── Hill saturation transformation ────────────────────────────────────────
    saturation_df = df[['date']].copy()
    log("\n[Step 3] Applying Hill saturation transformation...")
    for c in channels:
        col_in = f"{c}_adstock"
        col_out = f"{c}_saturation"
        df[col_out] = hill_saturation(df[col_in], alpha, gamma)
        saturation_df[col_out] = df[col_out]
        log(f"  {col_in} → {col_out}: mean={df[col_out].mean():.4f}, max={df[col_out].max():.4f}")

    saturation_path = inter / "03_saturation_features.csv"
    saturation_df.to_csv(saturation_path, index=False)
    log(f"\n  Saturation features saved → {saturation_path}")

    # ── Transformation statistics summary ─────────────────────────────────────
    log("\n[Step 4] Computing transformation statistics...")
    stat_rows = []
    for c in channels:
        raw = df[c]
        ads = df[f"{c}_adstock"]
        sat = df[f"{c}_saturation"]
        stat_rows.append({
            'channel': c,
            'raw_mean': round(raw.mean(), 2),
            'raw_std': round(raw.std(), 2),
            'raw_min': round(raw.min(), 2),
            'raw_max': round(raw.max(), 2),
            'adstock_mean': round(ads.mean(), 2),
            'adstock_std': round(ads.std(), 2),
            'adstock_max': round(ads.max(), 2),
            'saturation_mean': round(sat.mean(), 4),
            'saturation_std': round(sat.std(), 4),
            'saturation_max': round(sat.max(), 4),
            'carryover_ratio': round((ads.sum() - raw.sum()) / (raw.sum() + 1e-8), 4)
        })

    stats_df = pd.DataFrame(stat_rows)
    stats_path = inter / "03_transformation_stats.csv"
    stats_df.to_csv(stats_path, index=False)
    log(f"  Transformation stats saved → {stats_path}")

    # ── Save final transformed features ───────────────────────────────────────
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    output_cols = ['date', 'sales'] + \
                  [f"{c}_adstock" for c in channels] + \
                  [f"{c}_saturation" for c in channels]
    df[output_cols].to_csv(output_file, index=False)
    log(f"\n[Step 5] Transformed features saved → {output_file}")
    log(f"  Columns: {output_cols}")

    # ── Save log ───────────────────────────────────────────────────────────────
    log_path = inter / "03_feature_engineering_log.txt"
    with open(log_path, 'w') as f:
        f.write('\n'.join(log_lines))
    print(f"\nLog saved → {log_path}")

    print("\n=== Intermediate outputs saved ===")
    print(f"  {adstock_path}")
    print(f"  {saturation_path}")
    print(f"  {stats_path}")
    print(f"  {log_path}")
    print(f"  {output_file}  ← main output")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Feature engineering for MMM")
    parser.add_argument('--input', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--channels', required=True, help='Comma-separated channel names')
    parser.add_argument('--decay', type=float, default=0.5)
    parser.add_argument('--alpha', type=float, default=1.2)
    parser.add_argument('--gamma', type=float, default=0.5)
    parser.add_argument('--intermediate_dir', default='outputs/intermediate')

    # Legacy positional support
    if len(sys.argv) > 1 and not sys.argv[1].startswith('--'):
        feature_engineering(
            sys.argv[1], sys.argv[2],
            sys.argv[3].split(','),
            float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
        )
    else:
        args = parser.parse_args()
        feature_engineering(
            args.input, args.output,
            args.channels.split(','),
            args.decay, args.alpha, args.gamma,
            args.intermediate_dir
        )
