#!/usr/bin/env python3
"""
generate_synthetic_data.py
Generate realistic synthetic dataset for Marketing Mix Modelling (MMM) with channel-specific ROI.
"""

import pandas as pd
import numpy as np
import argparse
from pathlib import Path


def generate_synthetic_data(output_file: str, n_periods: int = 104, channels: list = None, seed: int = 42):
    """
    Generate a synthetic MMM dataset with realistic marketing contribution and channel-specific ROI.

    Parameters:
    - output_file: path to save CSV
    - n_periods: number of time periods (e.g., weeks)
    - channels: list of marketing channel names
    - seed: random seed for reproducibility
    """

    np.random.seed(seed)

    if channels is None:
        channels = ['tv', 'digital', 'search', 'social']

    # 1. Create date range
    dates = pd.date_range(start='2024-01-01', periods=n_periods, freq='W-MON')
    df = pd.DataFrame({'date': dates})

    # 2. Generate channel spends
    for c in channels:
        base = np.random.uniform(5000, 20000, size=n_periods)
        seasonal = 2000 * np.sin(2 * np.pi * np.arange(n_periods) / 52)
        noise = np.random.normal(0, 1000, size=n_periods)
        df[c] = np.maximum(base + seasonal + noise, 0)

    # 3. Define transformations: Adstock + Hill
    def adstock(series, decay):
        result = np.zeros_like(series)
        result[0] = series[0]
        for t in range(1, len(series)):
            result[t] = series[t] + decay * result[t - 1]
        return result

    def hill(series, alpha, gamma):
        series = series / (np.max(series) + 1e-8)  # normalize
        return (series ** alpha) / (series ** alpha + gamma ** alpha)

    # 4. Channel-specific parameters
    decays = {
        'tv': 0.6,
        'digital': 0.3,
        'search': 0.1,
        'social': 0.2
    }

    alpha = 1.5
    gamma = 0.5

    # 5. Realistic ROI targets per channel (from benchmark)
    roi_targets = {
        'search': 4.0,
        'digital': 2.5,
        'social': 2.0,
        'tv': 1.5
    }

    # Ensure all channels have an ROI target; else default to 2.0
    for c in channels:
        if c not in roi_targets:
            roi_targets[c] = 2.0

    # 6. Calculate per-channel marketing contributions and scale to hit target ROI
    marketing_contributions = {}
    total_spends = {}

    for c in channels:
        decay = decays.get(c, 0.3)
        adstocked = adstock(df[c].values, decay)
        transformed = hill(adstocked, alpha, gamma)

        total_spend = df[c].sum()
        total_spends[c] = total_spend
        raw_contribution = transformed.sum()

        # Scale factor to hit ROI target for this channel
        scale_factor = (roi_targets[c] * total_spend) / (raw_contribution + 1e-8)
        contribution = transformed * scale_factor

        marketing_contributions[c] = contribution

    # 7. Sum all channel contributions
    total_marketing_contribution = np.zeros(n_periods)
    for c in channels:
        total_marketing_contribution += marketing_contributions[c]

    # 8. Add baseline, trend, and noise
    baseline = 5000
    trend = np.linspace(0, 2000, n_periods)
    noise = np.random.normal(0, 1000, size=n_periods)

    sales = baseline + trend + total_marketing_contribution + noise

    # Ensure non-negative sales
    df['sales'] = np.maximum(np.round(sales, 0), 0)

    # 9. Save to CSV
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_file, index=False)

    # 10. Print ROI diagnostics (safe for pipeline)
    print(f"Synthetic MMM dataset saved to {output_file}")

    print("Channel ROI summary:")
    for c in channels:
        actual_roi = marketing_contributions[c].sum() / (total_spends[c] + 1e-8)
        print(f" - {c}: ROI target = {roi_targets[c]}, actual ROI = {actual_roi:.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic Marketing Mix Modelling dataset")
    parser.add_argument('--output', type=str, required=True, help='Output CSV file path')
    parser.add_argument('--n_periods', type=int, default=104, help='Number of time periods')
    parser.add_argument('--channels', type=str, default='tv,digital,search,social',
                        help='Comma-separated list of channels')
    parser.add_argument('--seed', type=int, default=42, help='Random seed for reproducibility')

    args = parser.parse_args()

    channels = args.channels.split(',')
    generate_synthetic_data(args.output, args.n_periods, channels, args.seed)