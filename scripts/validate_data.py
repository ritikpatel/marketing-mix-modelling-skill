#!/usr/bin/env python3
"""
validate_data.py
Data profiling and validation for Marketing Mix Modelling.

INTERMEDIATE OUTPUTS SAVED:
  outputs/intermediate/02_column_stats.csv        – per-column descriptive statistics
  outputs/intermediate/02_outlier_flags.csv       – rows flagged as outliers (Z-score > 3)
  outputs/intermediate/02_null_analysis.csv       – null count & % per column
  outputs/intermediate/02_date_gaps.csv           – detected gaps in the date series
  outputs/data_profile.json                       – structured validation summary (existing output)
  outputs/data_quality_report.md                  – human-readable quality report (existing output)
"""

import pandas as pd
import numpy as np
import json
import sys
import argparse
from pathlib import Path
from scipy.stats import zscore


def validate_data(input_file: str, output_file: str, intermediate_dir: str = "outputs/intermediate"):
    inter = Path(intermediate_dir)
    inter.mkdir(parents=True, exist_ok=True)
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)

    # ── Load data ──────────────────────────────────────────────────────────────
    if input_file.endswith('.csv'):
        df = pd.read_csv(input_file)
    else:
        df = pd.read_excel(input_file)

    required_columns = ['date', 'sales']
    channel_columns = [c for c in df.columns if c not in required_columns]

    missing_cols = [c for c in required_columns if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    df['date'] = pd.to_datetime(df['date'])
    issues = {}

    # ── Intermediate 1: Column statistics ─────────────────────────────────────
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    stats_rows = []
    for col in numeric_cols:
        s = df[col]
        stats_rows.append({
            'column': col,
            'count': s.count(),
            'mean': round(s.mean(), 4),
            'std': round(s.std(), 4),
            'min': round(s.min(), 4),
            '25%': round(s.quantile(0.25), 4),
            '50%': round(s.median(), 4),
            '75%': round(s.quantile(0.75), 4),
            'max': round(s.max(), 4),
            'null_count': int(s.isnull().sum()),
            'null_pct': round(s.isnull().mean() * 100, 2),
            'negative_count': int((s < 0).sum())
        })
    col_stats_df = pd.DataFrame(stats_rows)
    col_stats_path = inter / "02_column_stats.csv"
    col_stats_df.to_csv(col_stats_path, index=False)
    print(f"[Step 1] Column statistics saved → {col_stats_path}")

    # ── Intermediate 2: Null analysis ─────────────────────────────────────────
    null_rows = []
    for col in df.columns:
        null_count = int(df[col].isnull().sum())
        null_pct = round(df[col].isnull().mean() * 100, 2)
        flag = null_pct > 30
        if flag:
            issues[col] = "More than 30% nulls"
        null_rows.append({
            'column': col,
            'null_count': null_count,
            'null_pct': null_pct,
            'exceeds_30pct_threshold': flag
        })
    null_df = pd.DataFrame(null_rows)
    null_path = inter / "02_null_analysis.csv"
    null_df.to_csv(null_path, index=False)
    print(f"[Step 2] Null analysis saved → {null_path}")

    # ── Intermediate 3: Outlier detection ─────────────────────────────────────
    outlier_rows = []
    for col in channel_columns:
        if col in df.columns and pd.api.types.is_numeric_dtype(df[col]):
            z = zscore(df[col].fillna(0))
            outlier_mask = np.abs(z) > 3
            if outlier_mask.any():
                issues[col] = "Contains outliers (Z-score >3)"
            flagged = df[outlier_mask][['date', col]].copy()
            flagged['channel'] = col
            flagged['z_score'] = np.abs(z[outlier_mask])
            outlier_rows.append(flagged)

    if outlier_rows:
        outlier_df = pd.concat(outlier_rows, ignore_index=True)
    else:
        outlier_df = pd.DataFrame(columns=['date', 'channel', 'value', 'z_score'])

    outlier_path = inter / "02_outlier_flags.csv"
    outlier_df.to_csv(outlier_path, index=False)
    print(f"[Step 3] Outlier flags saved → {outlier_path} "
          f"({len(outlier_df)} outlier rows detected)")

    # ── Intermediate 4: Date gaps ──────────────────────────────────────────────
    date_sorted = df.sort_values('date')['date']
    diffs = date_sorted.diff().dt.days.dropna()
    gap_rows = []
    for i, (idx, diff) in enumerate(diffs.items()):
        gap_rows.append({
            'from_date': date_sorted.iloc[i],
            'to_date': date_sorted.iloc[i + 1],
            'gap_days': int(diff),
            'expected_days': 7,
            'is_gap': diff != 7
        })

    gaps_df = pd.DataFrame(gap_rows)
    gaps_path = inter / "02_date_gaps.csv"
    gaps_df.to_csv(gaps_path, index=False)
    n_gaps = int(gaps_df['is_gap'].sum())
    if n_gaps > 0:
        issues['date'] = f"Dates are not continuous ({n_gaps} non-7-day gaps detected)"
    print(f"[Step 4] Date gap analysis saved → {gaps_path} ({n_gaps} irregular gaps)")

    # ── Check sales negatives ──────────────────────────────────────────────────
    if 'sales' in df.columns and (df['sales'] < 0).any():
        issues['sales'] = "Sales contains negative values"

    # ── Duplicates ────────────────────────────────────────────────────────────
    if df.duplicated().any():
        issues['duplicates'] = "Duplicate rows detected"

    # ── Save main profile JSON ─────────────────────────────────────────────────
    profile = {
        'row_count': len(df),
        'column_count': len(df.columns),
        'date_range': {
            'start': str(df['date'].min().date()),
            'end': str(df['date'].max().date())
        },
        'channels': channel_columns,
        'issues': issues
    }
    with open(output_file, 'w') as f:
        json.dump(profile, f, indent=4)
    print(f"[Step 5] Data profile saved → {output_file}")

    # ── Save quality report markdown ───────────────────────────────────────────
    md_path = Path(output_file).parent / "data_quality_report.md"
    lines = [
        "# Data Quality Report\n",
        f"**Input:** `{input_file}`  \n",
        f"**Rows:** {len(df)}  |  **Columns:** {len(df.columns)}  \n",
        f"**Date Range:** {profile['date_range']['start']} → {profile['date_range']['end']}  \n",
        f"**Channels detected:** {', '.join(channel_columns)}\n\n",
        "## Issues\n"
    ]
    if issues:
        for k, v in issues.items():
            lines.append(f"- ⚠️ **{k}**: {v}\n")
    else:
        lines.append("✅ No major data issues detected.\n")

    lines += [
        "\n## Column Null Summary\n",
        null_df.to_markdown(index=False),
        "\n\n## Outliers Detected\n"
    ]
    if len(outlier_df) > 0:
        lines.append(outlier_df.to_markdown(index=False))
    else:
        lines.append("No outliers detected.\n")

    with open(md_path, 'w') as f:
        f.writelines(lines)
    print(f"[Step 6] Data quality report saved → {md_path}")

    # ── Summary ───────────────────────────────────────────────────────────────
    print("\n=== Intermediate outputs saved ===")
    print(f"  {col_stats_path}")
    print(f"  {null_path}")
    print(f"  {outlier_path}")
    print(f"  {gaps_path}")
    print(f"  {output_file}  ← data_profile.json")
    print(f"  {md_path}  ← data_quality_report.md")

    if issues:
        print("\nData issues found:")
        for k, v in issues.items():
            print(f"  - {k}: {v}")
    else:
        print("\nNo major data issues detected.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate MMM input data")
    parser.add_argument('--input', required=True, help='Input CSV/Excel file')
    parser.add_argument('--output', required=True, help='Output data_profile.json path')
    parser.add_argument('--intermediate_dir', default='outputs/intermediate',
                        help='Directory for intermediate outputs')

    # Legacy positional support
    if len(sys.argv) == 3 and not sys.argv[1].startswith('--'):
        validate_data(sys.argv[1], sys.argv[2])
    else:
        args = parser.parse_args()
        validate_data(args.input, args.output, args.intermediate_dir)
