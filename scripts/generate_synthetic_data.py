#!/usr/bin/env python3
"""
generate_synthetic_data.py
Generate realistic synthetic dataset for Marketing Mix Modelling (MMM).

INTERMEDIATE OUTPUTS SAVED:
  outputs/intermediate/01_raw_spends.csv          – raw channel spend series before adstock
  outputs/intermediate/01_channel_params.json     – ROI targets, decay rates, alpha, gamma used
  outputs/intermediate/01_contribution_summary.csv– per-channel contribution totals & actual ROI
  outputs/intermediate/01_generation_log.txt      – step-by-step generation log
  data/synthetic_mmm.csv                          – final synthetic dataset (main output)
"""

import pandas as pd
import numpy as np
import argparse
import json
from pathlib import Path


def generate_synthetic_data(
    output_file: str,
    n_periods: int = 104,
    channels: list = None,
    seed: int = 42,
    intermediate_dir: str = "outputs/intermediate"
):
    np.random.seed(seed)
    inter = Path(intermediate_dir)
    inter.mkdir(parents=True, exist_ok=True)
    log_lines = []

    def log(msg):
        print(msg)
        log_lines.append(msg)

    if channels is None:
        channels = ['tv', 'digital', 'search', 'social']

    log(f"=== Synthetic Data Generation Log ===")
    log(f"Seed: {seed} | Periods: {n_periods} | Channels: {channels}")

    # ── 1. Date range ──────────────────────────────────────────────────────────
    dates = pd.date_range(start='2024-01-01', periods=n_periods, freq='W-MON')
    df = pd.DataFrame({'date': dates})
    log(f"\n[Step 1] Date range: {dates[0].date()} → {dates[-1].date()}")

    # ── 2. Raw channel spends ──────────────────────────────────────────────────
    for c in channels:
        base = np.random.uniform(5000, 20000, size=n_periods)
        seasonal = 2000 * np.sin(2 * np.pi * np.arange(n_periods) / 52)
        noise = np.random.normal(0, 1000, size=n_periods)
        df[c] = np.maximum(base + seasonal + noise, 0)

    raw_spends_path = inter / "01_raw_spends.csv"
    df[['date'] + channels].to_csv(raw_spends_path, index=False)
    log(f"\n[Step 2] Raw channel spends generated and saved → {raw_spends_path}")
    for c in channels:
        log(f"  {c}: mean={df[c].mean():,.0f}, min={df[c].min():,.0f}, max={df[c].max():,.0f}")

    # ── 3. Transformation parameters ──────────────────────────────────────────
    decays = {'tv': 0.6, 'digital': 0.3, 'search': 0.1, 'social': 0.2}
    for c in channels:
        if c not in decays:
            decays[c] = 0.3

    alpha = 1.5
    gamma = 0.5

    roi_targets = {'search': 4.0, 'digital': 2.5, 'social': 2.0, 'tv': 1.5}
    for c in channels:
        if c not in roi_targets:
            roi_targets[c] = 2.0

    channel_params = {
        "alpha": alpha,
        "gamma": gamma,
        "decays": {c: decays.get(c, 0.3) for c in channels},
        "roi_targets": {c: roi_targets.get(c, 2.0) for c in channels}
    }
    params_path = inter / "01_channel_params.json"
    with open(params_path, 'w') as f:
        json.dump(channel_params, f, indent=4)
    log(f"\n[Step 3] Transformation parameters saved → {params_path}")
    log(f"  alpha={alpha}, gamma={gamma}")
    for c in channels:
        log(f"  {c}: decay={decays.get(c,0.3)}, roi_target={roi_targets.get(c,2.0)}")

    # ── 4. Adstock + Hill + ROI-scaled contributions ───────────────────────────
    def adstock(series, decay):
        result = np.zeros_like(series)
        result[0] = series[0]
        for t in range(1, len(series)):
            result[t] = series[t] + decay * result[t - 1]
        return result

    def hill(series, a, g):
        s = series / (np.max(series) + 1e-8)
        return (s ** a) / (s ** a + g ** a)

    marketing_contributions = {}
    total_spends = {}
    contribution_rows = []

    for c in channels:
        decay = decays.get(c, 0.3)
        adstocked = adstock(df[c].values, decay)
        transformed = hill(adstocked, alpha, gamma)

        total_spend = df[c].sum()
        total_spends[c] = total_spend
        raw_contrib = transformed.sum()

        scale_factor = (roi_targets.get(c, 2.0) * total_spend) / (raw_contrib + 1e-8)
        contribution = transformed * scale_factor
        marketing_contributions[c] = contribution

        actual_roi = contribution.sum() / (total_spend + 1e-8)
        contribution_rows.append({
            'channel': c,
            'total_spend': round(total_spend, 2),
            'total_contribution': round(contribution.sum(), 2),
            'roi_target': roi_targets.get(c, 2.0),
            'actual_roi': round(actual_roi, 4),
            'scale_factor': round(scale_factor, 6),
            'decay': decay
        })

    contrib_df = pd.DataFrame(contribution_rows)
    contrib_path = inter / "01_contribution_summary.csv"
    contrib_df.to_csv(contrib_path, index=False)
    log(f"\n[Step 4] Contribution summary saved → {contrib_path}")
    for row in contribution_rows:
        log(f"  {row['channel']}: spend={row['total_spend']:,.0f}, "
            f"contribution={row['total_contribution']:,.0f}, "
            f"ROI={row['actual_roi']:.2f} (target {row['roi_target']})")

    # ── 5. Assemble final sales ────────────────────────────────────────────────
    total_marketing = sum(marketing_contributions.values())
    baseline = 5000
    trend = np.linspace(0, 2000, n_periods)
    noise = np.random.normal(0, 1000, size=n_periods)
    sales = baseline + trend + total_marketing + noise
    df['sales'] = np.maximum(np.round(sales, 0), 0)

    log(f"\n[Step 5] Sales assembled:")
    log(f"  Baseline: {baseline}")
    log(f"  Trend: 0 → 2000 over {n_periods} periods")
    log(f"  Marketing contribution: mean={total_marketing.mean():,.0f}/period")
    log(f"  Final sales: mean={df['sales'].mean():,.0f}, "
        f"min={df['sales'].min():,.0f}, max={df['sales'].max():,.0f}")

    # ── 6. Save final output ───────────────────────────────────────────────────
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_file, index=False)
    log(f"\n[Step 6] Final dataset saved → {output_file} ({len(df)} rows, {len(df.columns)} columns)")

    # ── 7. Save log ────────────────────────────────────────────────────────────
    log_path = inter / "01_generation_log.txt"
    with open(log_path, 'w') as f:
        f.write('\n'.join(log_lines))
    print(f"Generation log saved → {log_path}")

    print("\n=== Intermediate outputs saved ===")
    print(f"  {raw_spends_path}")
    print(f"  {params_path}")
    print(f"  {contrib_path}")
    print(f"  {log_path}")
    print(f"  {output_file}  ← main output")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic MMM dataset")
    parser.add_argument('--output', type=str, required=True, help='Output CSV file path')
    parser.add_argument('--n_periods', type=int, default=104, help='Number of time periods')
    parser.add_argument('--channels', type=str, default='tv,digital,search,social',
                        help='Comma-separated list of channels')
    parser.add_argument('--seed', type=int, default=42, help='Random seed')
    parser.add_argument('--intermediate_dir', type=str, default='outputs/intermediate',
                        help='Directory to save intermediate outputs')

    args = parser.parse_args()
    channels = args.channels.split(',')
    generate_synthetic_data(args.output, args.n_periods, channels, args.seed, args.intermediate_dir)
