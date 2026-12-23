from pathlib import Path

import numpy as np
import pandas as pd


SEED = 42
N_USERS = 40_000
CHANNELS = ["Instagram Ads", "Google Search", "YouTube", "Email"]


def main() -> None:
    rng = np.random.default_rng(SEED)

    channel_weights = np.array([0.30, 0.28, 0.22, 0.20])
    channels = rng.choice(CHANNELS, size=N_USERS, p=channel_weights)

    groups = rng.choice(
        ["Control_Old_Ad", "Variant_New_Ad"],
        size=N_USERS,
        p=[0.50, 0.50],
    )
    devices = rng.choice(
        ["Mobile", "Desktop", "Tablet"],
        size=N_USERS,
        p=[0.58, 0.37, 0.05],
    )

    channel_base_click = {
        "Instagram Ads": 0.082,
        "Google Search": 0.095,
        "YouTube": 0.055,
        "Email": 0.118,
    }
    channel_base_cvr = {
        "Instagram Ads": 0.105,
        "Google Search": 0.125,
        "YouTube": 0.070,
        "Email": 0.145,
    }
    channel_spend = {
        "Instagram Ads": 2.15,
        "Google Search": 3.20,
        "YouTube": 4.40,
        "Email": 0.82,
    }
    device_spend_factor = {"Mobile": 1.00, "Desktop": 1.10, "Tablet": 0.95}

    variant_flag = (groups == "Variant_New_Ad").astype(float)
    channel_click_lift = np.array(
        [0.010 if channel == "Instagram Ads"
         else 0.012 if channel == "Google Search"
         else 0.004 if channel == "YouTube"
         else 0.016
         for channel in channels]
    )
    channel_click = np.array([channel_base_click[c] for c in channels])
    click_prob = np.clip(
        channel_click + channel_click_lift * variant_flag
        + (devices == "Desktop").astype(float) * 0.008,
        0.01,
        0.60,
    )
    clicked = rng.binomial(1, click_prob)

    channel_cvr = np.array([channel_base_cvr[c] for c in channels])
    channel_variant_lift = np.array(
        [0.018 if channel == "Instagram Ads"
         else 0.022 if channel == "Google Search"
         else 0.008 if channel == "YouTube"
         else 0.028
         for channel in channels]
    )
    converted_prob = np.where(
        clicked == 1,
        np.clip(
            channel_cvr
            + channel_variant_lift * variant_flag
            + (devices == "Desktop").astype(float) * 0.012
            - (devices == "Tablet").astype(float) * 0.005,
            0.01,
            0.55,
        ),
        0.0,
    )
    converted = rng.binomial(1, converted_prob)

    spend = np.array(
        [channel_spend[c] * device_spend_factor[d] for c, d in zip(channels, devices)]
    )
    spend *= rng.normal(1.0, 0.08, size=N_USERS)
    spend = np.clip(spend, 0.25, None)

    channel_revenue_mu = {
        "Instagram Ads": 48.0,
        "Google Search": 62.0,
        "YouTube": 36.0,
        "Email": 58.0,
    }
    revenue = np.zeros(N_USERS, dtype=float)
    for idx in np.flatnonzero(converted == 1):
        base = channel_revenue_mu[channels[idx]]
        variant_multiplier = 1.10 if groups[idx] == "Variant_New_Ad" else 1.0
        revenue[idx] = rng.lognormal(
            mean=np.log(max(base * variant_multiplier, 1.0)),
            sigma=0.32,
        )

    data = pd.DataFrame(
        {
            "user_id": np.arange(1, N_USERS + 1),
            "channel": channels,
            "campaign_group": groups,
            "device_type": devices,
            "ad_spend": np.round(spend, 2),
            "clicked": clicked,
            "converted": converted,
            "revenue_generated": np.round(revenue, 2),
        }
    )

    project_root = Path(__file__).resolve().parents[1]
    output_path = project_root / "data" / "campaign_data.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(output_path, index=False)
    print(
        f"Generated {len(data):,} rows at {output_path} "
        f"with seed={SEED}"
    )


if __name__ == "__main__":
    main()
