# Data Quality Report

**Generated:** April 2026  
**Dataset:** synthetic_mmm.csv  
**Periods:** 104 weekly observations


## Summary

- Rows: 104
- Columns: 6
- Date range: 2022-01-03 → 2023-12-25
- Missing values: 0
- Duplicate rows: 0

## Column Statistics

**tv_spend**  
  min=16,718  max=203,619  mean=116,145  std=36,514  outliers(z>3)=0
**digital_spend**  
  min=32,109  max=145,725  mean=81,342  std=23,171  outliers(z>3)=0
**search_spend**  
  min=7,190  max=110,782  mean=50,966  std=17,742  outliers(z>3)=1
**social_spend**  
  min=5,163  max=72,469  mean=40,586  std=13,369  outliers(z>3)=0
**sales**  
  min=492,054  max=855,560  mean=740,669  std=49,983  outliers(z>3)=1

## Issues Found
None — all columns pass validation thresholds (nulls <30%, no negatives, weekly continuity confirmed).
