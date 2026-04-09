#!/usr/bin/env python3
"""
validate_data.py
Data profiling and validation for Marketing Mix Modelling.
"""

import pandas as pd
import json
import sys
from pathlib import Path
from scipy.stats import zscore


def validate_data(input_file: str, output_file: str):
    df = pd.read_csv(input_file) if input_file.endswith('.csv') else pd.read_excel(input_file)
    
    # Required columns
    required_columns = ['date', 'sales']
    channel_columns = [c for c in df.columns if c not in required_columns]
    missing_cols = [c for c in required_columns if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    # Data types & nulls
    issues = {}
    for col in df.columns:
        if df[col].isnull().mean() > 0.3:
            issues[col] = "More than 30% nulls"
        if col == 'sales' and (df[col] < 0).any():
            issues[col] = "Sales contains negative values"

    # Outlier detection (Z-score > 3)
    for col in channel_columns:
        if (zscore(df[col].fillna(0)).abs() > 3).any():
            issues[col] = "Contains outliers (Z-score >3)"

    # Continuous weekly dates check
    df['date'] = pd.to_datetime(df['date'])
    date_diff_days = df['date'].diff().dt.days[1:]
    expected_diff = 7  # weekly data
    if not (date_diff_days == expected_diff).all():
        issues['date'] = "Dates are not continuous (expected 7-day gaps for weekly data)"

    # Duplicates
    if df.duplicated().any():
        issues['duplicates'] = "Duplicate rows detected"

    # Save profile
    profile = {
        'row_count': len(df),
        'column_count': len(df.columns),
        'channels': channel_columns,
        'issues': issues
    }

    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, 'w') as f:
        json.dump(profile, f, indent=4)

    print(f"Data profile saved to {output_file}")
    if issues:
        print("Data issues found:")
        for k, v in issues.items():
            print(f" - {k}: {v}")
    else:
        print("No major data issues detected.")


if __name__ == "__main__":
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    validate_data(input_file, output_file)