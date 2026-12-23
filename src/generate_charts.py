from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import norm


def wilson_interval(successes: int, n: int, confidence: float = 0.95):
    if n == 0:
        return 0.0, 0.0
    z = norm.ppf(1 - (1 - confidence) / 2)
    p_hat = successes / n
    denominator = 1 + z * z / n
    center = (p_hat + z * z / (2 * n)) / denominator
    margin = z * np.sqrt(p_hat * (1 - p_hat) / n + z * z / (4 * n * n)) / denominator
    return center - margin, center + margin


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    data_path = project_root / "data" / "campaign_data.csv"
    charts_dir = project_root / "outputs" / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(data_path)
    sns.set_theme(style="whitegrid", context="notebook")

    group_stats = (
        df.groupby("campaign_group")
        .agg(conversions=("converted", "sum"), n=("converted", "size"))
        .reset_index()
    )
    intervals = group_stats.apply(
        lambda row: wilson_interval(int(row["conversions"]), int(row["n"])),
        axis=1,
        result_type="expand",
    )
    group_stats["cvrs"] = group_stats["conversions"] / group_stats["n"]
    group_stats["ci_low"] = intervals[0]
    group_stats["ci_high"] = intervals[1]
    order = ["Control_Old_Ad", "Variant_New_Ad"]
    group_stats["campaign_group"] = pd.Categorical(
        group_stats["campaign_group"], categories=order, ordered=True
    )
    group_stats = group_stats.sort_values("campaign_group")
    colors = ["#4C78A8", "#F58518"]

    fig, ax = plt.subplots(figsize=(9, 6))
    x = np.arange(len(group_stats))
    yerr = np.vstack(
        [
            group_stats["cvrs"] - group_stats["ci_low"],
            group_stats["ci_high"] - group_stats["cvrs"],
        ]
    )
    ax.bar(
        x,
        group_stats["cvrs"],
        yerr=yerr,
        capsize=8,
        color=colors,
        width=0.62,
        edgecolor="white",
        linewidth=1,
    )
    ax.set_xticks(x, ["Control\nOld Ad", "Variant\nNew Ad"])
    ax.set_ylabel("Conversion Rate")
    ax.set_title("Conversion Rate Comparison with 95% Confidence Intervals")
    ax.yaxis.set_major_formatter(lambda value, _: f"{value:.1%}")
    for i, (_, row) in enumerate(group_stats.iterrows()):
        ax.text(i, row["cvrs"] + yerr[1, i] + 0.002, f"{row['cvrs']:.2%}",
                ha="center", va="bottom", fontweight="bold")
    fig.tight_layout()
    fig.savefig(charts_dir / "conversion_rate_comparison.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    channel_metrics = (
        df.groupby("channel")
        .agg(ad_spend=("ad_spend", "sum"), revenue=("revenue_generated", "sum"),
             conversions=("converted", "sum"))
        .assign(
            ROAS=lambda frame: frame["revenue"] / frame["ad_spend"].replace(0, np.nan),
            CAC=lambda frame: frame["ad_spend"] / frame["conversions"].replace(0, np.nan),
        )
        .reset_index()
    )

    fig, ax = plt.subplots(figsize=(9, 6))
    palette = {
        "Instagram Ads": "#E45756",
        "Google Search": "#4C78A8",
        "YouTube": "#54A24B",
        "Email": "#B279A2",
    }
    sns.scatterplot(
        data=channel_metrics,
        x="CAC",
        y="ROAS",
        hue="channel",
        palette=palette,
        s=260,
        ax=ax,
        edgecolor="white",
        linewidth=1.5,
    )
    ax.axhline(1.0, color="#8C8C8C", linestyle="--", linewidth=1.2)
    for _, row in channel_metrics.iterrows():
        ax.annotate(
            row["channel"],
            (row["CAC"], row["ROAS"]),
            xytext=(8, 7),
            textcoords="offset points",
            fontsize=9,
            fontweight="bold",
        )
    ax.set_xlabel("CAC (Ad Spend per Conversion)")
    ax.set_ylabel("ROAS (Revenue per Ad Dollar)")
    ax.set_title("ROAS vs CAC by Marketing Channel")
    ax.legend(title="Channel", bbox_to_anchor=(1.02, 1), loc="upper left")
    ax.xaxis.set_major_formatter(lambda value, _: f"${value:.0f}")
    fig.tight_layout()
    fig.savefig(charts_dir / "roas_vs_cac_by_channel.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    device_stats = (
        df.groupby(["device_type", "campaign_group"])
        .agg(users=("converted", "size"), conversions=("converted", "sum"))
        .reset_index()
    )
    device_stats["lift"] = 0.0
    for device in device_stats["device_type"].unique():
        mask = device_stats["device_type"] == device
        subset = device_stats[mask].set_index("campaign_group")
        control = subset.loc["Control_Old_Ad", "conversions"] / subset.loc["Control_Old_Ad", "users"]
        variant = subset.loc["Variant_New_Ad", "conversions"] / subset.loc["Variant_New_Ad", "users"]
        device_stats.loc[device_stats["device_type"] == device, "lift"] = (
            variant - control
        ) / control

    device_lift = (
        device_stats[["device_type", "lift"]]
        .drop_duplicates()
        .sort_values("lift", ascending=False)
    )
    fig, ax = plt.subplots(figsize=(9, 6))
    sns.barplot(
        data=device_lift,
        x="device_type",
        y="lift",
        hue="device_type",
        palette="viridis",
        legend=False,
        ax=ax,
    )
    ax.axhline(0, color="black", linewidth=1)
    ax.yaxis.set_major_formatter(lambda value, _: f"{value:.1%}")
    ax.set_xlabel("Device Type")
    ax.set_ylabel("Relative Conversion-Rate Lift")
    ax.set_title("Device-Level Campaign Lift")
    for i, (_, row) in enumerate(device_lift.iterrows()):
        ax.text(i, row["lift"] + 0.003, f"{row['lift']:.1%}",
                ha="center", va="bottom", fontweight="bold")
    fig.tight_layout()
    fig.savefig(charts_dir / "device_level_campaign_lift.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved 3 charts to {charts_dir}")


if __name__ == "__main__":
    main()
