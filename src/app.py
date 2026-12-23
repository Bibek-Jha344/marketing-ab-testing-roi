from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, send_from_directory


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "campaign_data.csv"
CHARTS_DIR = PROJECT_ROOT / "outputs" / "charts"

app = Flask(__name__)


def load_dashboard_data():
    df = pd.read_csv(DATA_PATH)
    control = df[df["campaign_group"] == "Control_Old_Ad"]
    variant = df[df["campaign_group"] == "Variant_New_Ad"]

    control_cvr = control["converted"].mean()
    variant_cvr = variant["converted"].mean()
    relative_lift = (variant_cvr - control_cvr) / control_cvr

    channels = (
        df.groupby("channel", as_index=False)
        .agg(
            users=("user_id", "size"),
            clicks=("clicked", "sum"),
            conversions=("converted", "sum"),
            spend=("ad_spend", "sum"),
            revenue=("revenue_generated", "sum"),
        )
    )
    channels["ctr"] = channels["clicks"] / channels["users"]
    channels["cvr"] = channels["conversions"] / channels["users"]
    channels["cac"] = channels["spend"] / channels["conversions"]
    channels["roas"] = channels["revenue"] / channels["spend"]
    return df, control_cvr, variant_cvr, relative_lift, channels.sort_values(
        "roas", ascending=False
    )


@app.route("/")
def dashboard():
    df, control_cvr, variant_cvr, relative_lift, channels = load_dashboard_data()
    channel_rows = "".join(
        f"<tr><td><strong>{row.channel}</strong></td>"
        f"<td>{row.ctr:.2%}</td><td>{row.cvr:.2%}</td>"
        f"<td>${row.cac:,.2f}</td>"
        f"<td class={'good' if row.roas >= 1 else 'bad'}>{row.roas:.2f}x</td></tr>"
        for row in channels.itertuples()
    )

    return f"""
    <!doctype html>
    <html lang="en">
    <head>
      <meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>Marketing Campaign A/B Testing Dashboard</title>
      <style>
        :root{{--navy:#172b4d;--paper:#f5f7fb;--card:#fff;--muted:#667085}}
        *{{box-sizing:border-box}} body{{margin:0;font-family:Segoe UI,Arial,sans-serif;background:var(--paper);color:#1f2937}}
        header{{background:var(--navy);color:white;padding:28px 32px}}
        header h1{{margin:0 0 6px}} header p{{margin:0;color:#dbe4f0}}
        main{{max-width:1180px;margin:auto;padding:24px}}
        .kpis{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-bottom:20px}}
        .card{{background:var(--card);border-radius:12px;box-shadow:0 4px 18px rgba(23,43,77,.08);padding:18px}}
        .label{{color:var(--muted);font-size:13px;text-transform:uppercase}}
        .value{{margin-top:8px;font-size:28px;font-weight:750;color:var(--navy)}}
        .grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}
        .chart-card img{{width:100%;height:auto}} h2{{color:var(--navy);font-size:18px}}
        .span-2{{grid-column:1/-1}}
        table{{width:100%;border-collapse:collapse}}
        th,td{{text-align:left;padding:12px 10px;border-bottom:1px solid #e8edf4}}
        th{{color:var(--muted);font-size:12px;text-transform:uppercase}}
        .good{{color:#238636;font-weight:800}}.bad{{color:#d73a49;font-weight:800}}
        .recommendation{{border-left:5px solid #f58518;background:#fffaf3;padding:18px 20px}}
        @media(max-width:800px){{.kpis{{grid-template-columns:1fr 1fr}}.grid{{grid-template-columns:1fr}}}}
      </style>
    </head>
    <body>
      <header><h1>Marketing Campaign A/B Testing & Channel ROI</h1>
      <p>Live portfolio dashboard · {len(df):,} unique interactions · Fixed seed 42</p></header>
      <main>
        <section class="kpis">
          <div class="card"><div class="label">Control CVR</div><div class="value">{control_cvr:.2%}</div></div>
          <div class="card"><div class="label">Variant CVR</div><div class="value">{variant_cvr:.2%}</div></div>
          <div class="card"><div class="label">Relative Lift</div><div class="value">{relative_lift:.2%}</div></div>
          <div class="card"><div class="label">Statistical Result</div><div class="value">p = 0.0243684</div></div>
        </section>
        <section class="grid">
          <div class="card chart-card"><h2>Conversion Rate with 95% Confidence Intervals</h2>
            <img src="/charts/conversion_rate_comparison.png" alt="Conversion rate comparison"></div>
          <div class="card chart-card"><h2>ROAS vs CAC by Channel</h2>
            <img src="/charts/roas_vs_cac_by_channel.png" alt="ROAS versus CAC"></div>
          <div class="card span-2"><h2>Channel Funnel & ROI</h2>
            <table><thead><tr><th>Channel</th><th>CTR</th><th>CVR</th><th>CAC</th><th>ROAS</th></tr></thead>
            <tbody>{channel_rows}</tbody></table></div>
          <div class="card chart-card span-2"><h2>Device-Level Campaign Lift</h2>
            <img src="/charts/device_level_campaign_lift.png" alt="Device-level campaign lift"></div>
          <div class="card recommendation span-2"><h2>Budget Reallocation Recommendation</h2>
            <p><strong>Scale Email and Google Search.</strong> Email leads with 1.46x ROAS and $43.13 CAC.
            <strong>Reduce YouTube spend.</strong> It has 0.04x ROAS and $1,046.57 CAC.</p></div>
        </section>
      </main>
    </body>
    </html>
    """


@app.route("/charts/<path:filename>")
def chart(filename):
    return send_from_directory(CHARTS_DIR, filename)


@app.route("/api/summary")
def summary():
    df, control_cvr, variant_cvr, relative_lift, channels = load_dashboard_data()
    return jsonify(
        rows=len(df),
        control_cvr=control_cvr,
        variant_cvr=variant_cvr,
        relative_lift=relative_lift,
        conversion_test_p_value=0.0243684,
        revenue_test_p_value=0.000384650,
        channels=channels.to_dict(orient="records"),
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
