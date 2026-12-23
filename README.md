# Marketing Campaign A/B Testing & Channel ROI Analysis

A complete, reproducible marketing analytics portfolio project that evaluates a
new advertising creative against the existing control campaign. It combines
synthetic interaction-level data, formal statistical hypothesis tests, funnel
and ROI modeling, publication-quality visualizations, and budget
reallocation guidance.

## Executive Summary

- The **Variant_New_Ad** increased conversion rate by **22.61% relative**:
  from **1.09%** in the Control to **1.34%** in the Variant.
- The improvement was **statistically significant**:
  Chi-square p-value **0.0243684**; 95% confidence interval for absolute
  lift **[0.00032047, 0.00461238]**.
- Revenue per user also increased significantly:
  Welch's t-test p-value **0.000384650**; mean difference
  **$0.2510 per user** and 95% CI **[$0.1124, $0.3895]**.
- **Email** is the strongest channel (ROAS **1.46x**, CAC **$43.13**).
- **YouTube** is the clear poor-ROI channel (ROAS **0.04x**, CAC
  **$1,046.57**) and should receive a reduced budget.

## Experiment Design

The synthetic dataset contains **40,000 unique users** split roughly 50/50
between `Control_Old_Ad` and `Variant_New_Ad`. The experiment covers:

- Channels: Instagram Ads, Google Search, YouTube, and Email
- Devices: Mobile, Desktop, and Tablet
- Events: impressions represented by each interaction, click, conversion,
  ad spend, and revenue
- Random seed: `42`
- Unit of analysis: a single user interaction

Variant performance was modeled with higher click probability, higher
conditional conversion probability, and higher revenue after conversion.
YouTube was modeled with high effective spend and low conversion/revenue
performance to create a realistic weak-ROI segment.

## Funnel Metrics

- **CTR** = clicks / users
- **CVR** = conversions / users
- **CAC** = total ad spend / conversions
- **ROAS** = revenue generated / ad spend

Overall campaign metrics:

| Metric | Result |
|---|---:|
| CTR | 9.57% |
| CVR (conversion/user) | 1.21% |
| CVR (conversion/click) | 12.69% |
| CAC | $228.22 |
| ROAS | 0.26x |

## Statistical Test Results

### Conversion-rate lift

| Group | Conversions | Users | CVR |
|---|---:|---:|---:|
| Control_Old_Ad | 217 | 19,890 | 1.09% |
| Variant_New_Ad | 269 | 20,110 | 1.34% |

- Absolute CVR lift: **0.246642 percentage points**
- Relative CVR lift: **22.61%**
- Chi-square statistic: **5.0682**
- Degrees of freedom: **1**
- Exact p-value: **0.0243684**
- 95% CI for absolute lift: **[0.00032047, 0.00461238]**
- Conclusion: **Statistically significant at alpha = 0.05**

This supports using the Variant creative for rollout, subject to longer-term
holdout validation and business-cost constraints.

### Revenue per user

Welch's t-test was used because conversion revenue may have unequal variances
and the groups are independent.

- Control mean: **$0.6066 per user**
- Variant mean: **$0.8575 per user**
- Variant - Control difference: **$0.2510**
- Welch t-statistic: **-3.5507**
- Exact p-value: **0.000384650**
- 95% CI: **[$0.1124, $0.3895]**
- Conclusion: **Statistically significant at alpha = 0.05**

## Channel-Level Results

| Channel | CTR | CVR | CAC | ROAS |
|---|---:|---:|---:|---:|
| Email | 12.65% | 1.97% | $43.13 | 1.46x |
| Google Search | 10.65% | 1.40% | $236.60 | 0.29x |
| Instagram Ads | 9.61% | 1.13% | $197.44 | 0.28x |
| YouTube | 5.46% | 0.44% | $1,046.57 | 0.04x |

## Visual Charts

### Conversion Rate Comparison

![Conversion Rate Comparison](outputs/charts/conversion_rate_comparison.png)

### ROAS vs CAC by Channel

![ROAS vs CAC by Channel](outputs/charts/roas_vs_cac_by_channel.png)

### Device-Level Campaign Lift

![Device-Level Campaign Lift](outputs/charts/device_level_campaign_lift.png)

## Budget Reallocation Recommendations

1. **Increase Email budget first.** Email is the only channel above the
   1.00x ROAS breakeven threshold and has the lowest CAC.
2. **Use Google Search as the second-priority growth channel.** It has the
   second-best ROAS in the current dataset and strong conversion performance.
3. **Reduce YouTube spend substantially.** YouTube has the lowest ROAS
   (0.04x) and the highest CAC ($1,046.57), so further spend would be
   difficult to justify without stronger targeting or creative changes.
4. **Retain a controlled Instagram experiment.** It is marginally behind
   Google Search on ROAS and may improve with a stronger audience or creative
   refresh.
5. **Roll out the Variant with a phased holdout.** Keep a control segment
   available to validate that the observed lift persists outside this synthetic
   dataset.

## Project Structure

```text
.
|-- data/
|   `-- campaign_data.csv
|-- src/
|   |-- generate_data.py
|   |-- statistical_analysis.py
|   `-- generate_charts.py
|-- outputs/
|   |-- statistical_summary.txt
|   |-- test_results.csv
|   |-- channel_metrics.csv
|   `-- charts/
|-- requirements.txt
`-- README.md
```

## Setup and Execution

From the project root:

```powershell
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" src/generate_data.py
& ".\.venv\Scripts\python.exe" src/statistical_analysis.py
& ".\.venv\Scripts\python.exe" src/generate_charts.py
```

The generated analysis is available in
[outputs/statistical_summary.txt](outputs/statistical_summary.txt).

## Live Dashboard

Install Flask and start the local dashboard:

```powershell
& ".\.venv\Scripts\python.exe" -m pip install Flask
& ".\.venv\Scripts\python.exe" src/app.py
```

Open `http://localhost:5000/`. The JSON summary endpoint is available at
`http://localhost:5000/api/summary`.
