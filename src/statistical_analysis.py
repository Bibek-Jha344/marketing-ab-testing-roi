from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, norm, t, ttest_ind


def welch_ci(a: np.ndarray, b: np.ndarray, alpha: float = 0.05) -> tuple[float, float]:
    diff = np.mean(b) - np.mean(a)
    se = np.sqrt(np.var(a, ddof=1) / len(a) + np.var(b, ddof=1) / len(b))
    df = (
        (np.var(a, ddof=1) / len(a) + np.var(b, ddof=1) / len(b)) ** 2
        / (
            (np.var(a, ddof=1) / len(a)) ** 2 / (len(a) - 1)
            + (np.var(b, ddof=1) / len(b)) ** 2 / (len(b) - 1)
        )
    )
    critical = t.ppf(1 - alpha / 2, df)
    return float(diff - critical * se), float(diff + critical * se)


def difference_of_proportions_ci(
    conversions_a: int,
    n_a: int,
    conversions_b: int,
    n_b: int,
    alpha: float = 0.05,
) -> tuple[float, float]:
    p_a = conversions_a / n_a
    p_b = conversions_b / n_b
    diff = p_b - p_a
    se = np.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    critical = norm.ppf(1 - alpha / 2)
    return float(diff - critical * se), float(diff + critical * se)


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    data_path = project_root / "data" / "campaign_data.csv"
    output_dir = project_root / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(data_path)
    df = df.drop_duplicates(subset="user_id")
    df = df[
        df["channel"].isin(["Instagram Ads", "Google Search", "YouTube", "Email"])
        & df["campaign_group"].isin(["Control_Old_Ad", "Variant_New_Ad"])
        & df["device_type"].isin(["Mobile", "Desktop", "Tablet"])
    ].copy()
    df["ad_spend"] = df["ad_spend"].clip(lower=0)
    df["revenue_generated"] = df["revenue_generated"].clip(lower=0)

    summary_lines = [
        "MARKETING CAMPAIGN A/B TEST & CHANNEL ROI ANALYSIS",
        "=" * 54,
        f"Rows analyzed: {len(df):,}",
        f"Unique users: {df['user_id'].nunique():,}",
        "",
        "FUNNEL METRICS",
        "-" * 54,
    ]

    def funnel(group: pd.DataFrame) -> dict:
        conversions = int(group["converted"].sum())
        clicks = int(group["clicked"].sum())
        spend = float(group["ad_spend"].sum())
        revenue = float(group["revenue_generated"].sum())
        return {
            "CTR": clicks / len(group),
            "CVR_over_users": conversions / len(group),
            "CVR_among_clickers": conversions / clicks if clicks else 0.0,
            "CAC": spend / conversions if conversions else np.inf,
            "ROAS": revenue / spend if spend else 0.0,
        }

    overall = funnel(df)
    summary_lines.extend(
        [
            f"Overall CTR: {overall['CTR']:.2%}",
            f"Overall CVR (conversion/user): {overall['CVR_over_users']:.2%}",
            f"Overall CVR (conversion/click): {overall['CVR_among_clickers']:.2%}",
            f"Overall CAC: ${overall['CAC']:.2f}",
            f"Overall ROAS: {overall['ROAS']:.2f}x",
            "",
            "CHANNEL FUNNEL AND ROI",
            "-" * 54,
        ]
    )

    channel_rows = []
    for channel in ["Instagram Ads", "Google Search", "YouTube", "Email"]:
        metrics = funnel(df[df["channel"] == channel])
        channel_rows.append({"channel": channel, **metrics})
        summary_lines.append(
            f"{channel}: CTR={metrics['CTR']:.2%}, "
            f"CVR(user)={metrics['CVR_over_users']:.2%}, "
            f"CAC=${metrics['CAC']:.2f}, ROAS={metrics['ROAS']:.2f}x"
        )

    control = df[df["campaign_group"] == "Control_Old_Ad"]
    variant = df[df["campaign_group"] == "Variant_New_Ad"]

    control_metrics = funnel(control)
    variant_metrics = funnel(variant)
    summary_lines.extend(
        [
            "",
            "CAMPAIGN GROUP FUNNEL",
            "-" * 54,
            f"Control: CTR={control_metrics['CTR']:.2%}, "
            f"CVR={control_metrics['CVR_over_users']:.2%}, "
            f"CAC=${control_metrics['CAC']:.2f}, "
            f"ROAS={control_metrics['ROAS']:.2f}x",
            f"Variant: CTR={variant_metrics['CTR']:.2%}, "
            f"CVR={variant_metrics['CVR_over_users']:.2%}, "
            f"CAC=${variant_metrics['CAC']:.2f}, "
            f"ROAS={variant_metrics['ROAS']:.2f}x",
        ]
    )

    contingency = pd.crosstab(df["campaign_group"], df["converted"])
    chi2, chi_p, dof, expected = chi2_contingency(contingency, correction=False)

    control_conv = int(control["converted"].sum())
    variant_conv = int(variant["converted"].sum())
    n_control = len(control)
    n_variant = len(variant)
    p_control = control_conv / n_control
    p_variant = variant_conv / n_variant
    diff = p_variant - p_control
    rel_lift = diff / p_control
    ci_low, ci_high = difference_of_proportions_ci(
        control_conv, n_control, variant_conv, n_variant
    )

    control_revenue = control["revenue_generated"].to_numpy()
    variant_revenue = variant["revenue_generated"].to_numpy()
    welch_stat, welch_p = ttest_ind(
        control_revenue,
        variant_revenue,
        equal_var=False,
        alternative="two-sided",
    )
    revenue_ci_low, revenue_ci_high = welch_ci(control_revenue, variant_revenue)

    summary_lines.extend(
        [
            "",
            "FORMAL STATISTICAL HYPOTHESIS TESTS",
            "-" * 54,
            "1) Conversion-rate lift: Two-proportion Z-test equivalence",
            f"Control conversions: {control_conv:,}/{n_control:,} "
            f"(CVR={p_control:.2%})",
            f"Variant conversions: {variant_conv:,}/{n_variant:,} "
            f"(CVR={p_variant:.2%})",
            f"Absolute lift: {diff:.4f} ({diff:.2%})",
            f"Relative lift: {rel_lift:.2%}",
            f"95% CI for absolute lift: [{ci_low:.4f}, {ci_high:.4f}]",
            f"Chi-square statistic: {chi2:.4f}",
            f"Chi-square degrees of freedom: {dof}",
            f"Chi-square exact p-value: {chi_p:.6g}",
            f"Conclusion (alpha=0.05): "
            f"{'STATISTICALLY SIGNIFICANT' if chi_p < 0.05 else 'NOT SIGNIFICANT'}",
            "",
            "2) Revenue per user: Welch's independent-samples t-test",
            f"Control mean revenue/user: ${np.mean(control_revenue):.4f}",
            f"Variant mean revenue/user: ${np.mean(variant_revenue):.4f}",
            f"Mean difference (Variant - Control): "
            f"${np.mean(variant_revenue) - np.mean(control_revenue):.4f}",
            f"95% CI for mean difference: "
            f"[${revenue_ci_low:.4f}, ${revenue_ci_high:.4f}]",
            f"Welch t-statistic: {welch_stat:.4f}",
            f"Welch exact p-value: {welch_p:.6g}",
            f"Conclusion (alpha=0.05): "
            f"{'STATISTICALLY SIGNIFICANT' if welch_p < 0.05 else 'NOT SIGNIFICANT'}",
            "",
            "CHANNEL RANKING AND RECOMMENDATION",
            "-" * 54,
        ]
    )

    ranked = sorted(channel_rows, key=lambda x: x["ROAS"], reverse=True)
    for rank, row in enumerate(ranked, start=1):
        summary_lines.append(
            f"{rank}. {row['channel']} - ROAS={row['ROAS']:.2f}x, "
            f"CAC=${row['CAC']:.2f}"
        )
    poor = min(channel_rows, key=lambda x: x["ROAS"])
    summary_lines.append(
        f"Budget recommendation: reallocate spend away from "
        f"{poor['channel']} (lowest ROAS={poor['ROAS']:.2f}x) "
        "toward Email and Google Search."
    )

    summary_path = output_dir / "statistical_summary.txt"
    summary_path.write_text("\n".join(summary_lines), encoding="utf-8")

    pd.DataFrame(channel_rows).to_csv(
        output_dir / "channel_metrics.csv", index=False
    )
    pd.DataFrame(
        [
            {
                "metric": "conversion_rate",
                "control": p_control,
                "variant": p_variant,
                "absolute_lift": diff,
                "relative_lift": rel_lift,
                "ci_low": ci_low,
                "ci_high": ci_high,
                "p_value": chi_p,
            },
            {
                "metric": "revenue_per_user",
                "control": np.mean(control_revenue),
                "variant": np.mean(variant_revenue),
                "absolute_lift": np.mean(variant_revenue) - np.mean(control_revenue),
                "ci_low": revenue_ci_low,
                "ci_high": revenue_ci_high,
                "p_value": welch_p,
            },
        ]
    ).to_csv(output_dir / "test_results.csv", index=False)

    print(f"Wrote statistical summary to {summary_path}")


if __name__ == "__main__":
    main()
