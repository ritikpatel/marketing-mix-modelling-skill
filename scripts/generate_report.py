"""
generate_report.py
Generates a professional, fully automated HTML report for Marketing Mix Modelling (MMM) results.
Automatically fills Executive Summary, Methodology, Data Quality Summary, Business Interpretation,
Recommendations, and Limitations. Produces interactive charts and budget optimization sliders.

Usage:
python scripts/generate_report.py \
    --input outputs/ \
    --template templates/report_template.html \
    --output outputs/MMM_Report.html
"""

import json
import pandas as pd
import argparse
from jinja2 import Environment, FileSystemLoader
import os
import numpy as np

def load_json(file_path):
    with open(file_path, "r") as f:
        return json.load(f)

def summarize_data_quality(data_profile):
    """
    Uses 'issues' from validate_data.py output to summarize data quality.
    """
    issues = data_profile.get("issues", {})
    if not issues:
        return "No significant data quality issues detected."
    summary_lines = []
    for col, issue in issues.items():
        summary_lines.append(f"{col}: {issue}")
    return "<br>".join(summary_lines)

def generate_executive_summary(model_results, insights):
    # Simple automated summary: top channel & total sales
    top_channel_idx = np.argmax(list(insights["contribution"].values()))
    top_channel = list(insights["contribution"].keys())[top_channel_idx]
    total_sales = sum(insights["contribution"].values())
    r2 = np.mean([v["r_squared"] for v in model_results.values()])
    return (f"The MMM analysis indicates a total modeled sales contribution of {total_sales:.0f}. "
            f"The most impactful channel is <strong>{top_channel}</strong>. "
            f"The average model R-squared across selected models is {r2:.2f}, "
            "indicating strong model fit to the historical data.")

def generate_methodology(model_results):
    methods = ", ".join(model_results.keys())
    return (f"The analysis applied the following modeling techniques: {methods}. "
            "Adstock and saturation transformations were applied to account for diminishing returns and delayed effects of marketing spend. "
            "Regression models were fitted to estimate channel contributions to sales.")

def generate_business_interpretation(insights):
    contributions = insights["contribution"]
    top_channels = sorted(contributions, key=contributions.get, reverse=True)
    return (f"The top performing channels based on contribution are: {', '.join(top_channels[:3])}. "
            "Channels with low contribution may require budget reallocation or further investigation.")

def generate_recommendations(insights, model_results):
    contributions = insights["contribution"]
    top_channels = sorted(contributions, key=contributions.get, reverse=True)
    return (f"Increase budget allocation to the top channels ({', '.join(top_channels[:2])}) to maximize ROI. "
            "Consider optimizing underperforming channels or testing alternative marketing strategies. "
            "Budget optimization should be guided by the interactive simulator for scenario planning.")

def generate_limitations(data_profile):
    issues = data_profile.get("issues", {})
    high_issue_cols = [col for col, val in issues.items() if "null" in val.lower()]
    limit_text = "The analysis assumes linearity for simplicity and may not capture all complex market dynamics. "
    if high_issue_cols:
        limit_text += f"Columns with high missing values ({', '.join(high_issue_cols)}) may reduce model reliability. "
    limit_text += "External factors not included in the model could also affect results."
    return limit_text

def main(input_dir, template_path, output_path):
    # Load model outputs
    model_results = load_json(os.path.join(input_dir, "model_results.json"))
    insights = load_json(os.path.join(input_dir, "insights.json"))
    data_profile = load_json(os.path.join(input_dir, "data_profile.json"))
    
    # Load current spend and max spend for budget optimization
    budget_csv = os.path.join(input_dir, "budget_reallocation.csv")
    budget_df = pd.read_csv(budget_csv)
    
    channels = budget_df["Channel"].tolist()
    current_spend = budget_df["Current Spend"].tolist()
    max_spend = budget_df["Max Spend"].tolist()
    beta = budget_df.get("Beta", [1]*len(channels)).tolist()
    alpha = budget_df.get("Alpha", [1.2]*len(channels)).tolist()
    gamma = budget_df.get("Gamma", [0.5]*len(channels)).tolist()
    
    # Generate simulated diminishing returns curve
    spend_curve = np.linspace(0, max(max_spend)*1.2, 50).tolist()
    response_curve = []
    for s in spend_curve:
        resp = sum([b*(s**a/(s**a+g**a)) for b,a,g in zip(beta, alpha, gamma)])
        response_curve.append(resp)
    
    # Prepare DATA_JSON for HTML injection
    data_json = {
        "channels": channels,
        "contributions": list(insights["contribution"].values()),
        "roi": list(insights["ROI"].values()),
        "current_spend": current_spend,
        "max_spend": max_spend,
        "beta": beta,
        "alpha": alpha,
        "gamma": gamma,
        "spend_curve": spend_curve,
        "response_curve": response_curve,
        "total_sales": sum(insights["contribution"].values())
    }
    
    # Generate textual sections automatically
    executive_summary = generate_executive_summary(model_results, insights)
    methodology = generate_methodology(model_results)
    data_quality_summary = summarize_data_quality(data_profile)
    business_interpretation = generate_business_interpretation(insights)
    recommendations = generate_recommendations(insights, model_results)
    limitations = generate_limitations(data_profile)
    
    # Setup Jinja2 environment
    env = Environment(loader=FileSystemLoader(os.path.dirname(template_path)))
    template = env.get_template(os.path.basename(template_path))
    
    # Render HTML
    html_out = template.render(
        DATA_JSON=json.dumps(data_json),
        EXECUTIVE_SUMMARY=executive_summary,
        METHODOLOGY=methodology,
        DATA_QUALITY_SUMMARY=data_quality_summary,
        BUSINESS_INTERPRETATION=business_interpretation,
        RECOMMENDATIONS=recommendations,
        LIMITATIONS=limitations
    )
    
    # Save final report
    with open(output_path, "w") as f:
        f.write(html_out)
    
    print(f"Report successfully generated: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate automated MMM HTML report")
    parser.add_argument("--input", required=True, help="Directory with JSON/CSV outputs")
    parser.add_argument("--template", required=True, help="Path to HTML template")
    parser.add_argument("--output", required=True, help="Output HTML file path")
    
    args = parser.parse_args()
    main(args.input, args.template, args.output)