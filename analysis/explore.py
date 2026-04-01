"""
explore.py
Generates exploratory charts from runs.csv and saves them to docs/charts/.
Run: python3 analysis/explore.py
"""

import csv
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns
import pandas as pd

RUNS_CSV = Path(__file__).parent.parent / "data" / "processed" / "runs.csv"
CHARTS_DIR = Path(__file__).parent.parent / "docs" / "charts"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)

# ── style ─────────────────────────────────────────────────────────────────────
STRAVA_ORANGE = "#FC4C02"
PALETTE = sns.color_palette("muted")
sns.set_theme(style="whitegrid", font_scale=1.1)
plt.rcParams.update({"figure.dpi": 150, "savefig.bbox": "tight"})


def load():
    df = pd.read_csv(RUNS_CSV, parse_dates=["date"])
    df = df[df["distance_km"] > 0].copy()
    return df


# ── chart helpers ─────────────────────────────────────────────────────────────

def save(fig, name):
    path = CHARTS_DIR / name
    fig.savefig(path)
    plt.close(fig)
    print(f"  saved {path.name}")


# ── 1. Annual mileage bar chart ───────────────────────────────────────────────

def chart_annual_distance(df):
    annual = df.groupby("year")["distance_km"].sum().reset_index()
    # Exclude partial first/last years only if very thin
    fig, ax = plt.subplots(figsize=(12, 5))
    bars = ax.bar(annual["year"], annual["distance_km"], color=STRAVA_ORANGE, width=0.7, edgecolor="white")
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in annual["distance_km"]], padding=4, fontsize=9)
    ax.set_title("Annual Running Distance (km)", fontsize=14, fontweight="bold")
    ax.set_xlabel("Year")
    ax.set_ylabel("Distance (km)")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.set_xticks(annual["year"])
    ax.tick_params(axis="x", rotation=45)
    save(fig, "01_annual_distance.png")


# ── 2. Monthly distance heatmap ───────────────────────────────────────────────

def chart_monthly_heatmap(df):
    df2 = df.copy()
    df2["year"] = df2["date"].dt.year
    df2["month"] = df2["date"].dt.month
    pivot = df2.groupby(["year", "month"])["distance_km"].sum().unstack(fill_value=0)
    pivot.columns = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

    fig, ax = plt.subplots(figsize=(14, 7))
    sns.heatmap(pivot, annot=True, fmt=".0f", cmap="YlOrRd", linewidths=0.5,
                cbar_kws={"label": "km"}, ax=ax)
    ax.set_title("Monthly Running Distance Heatmap (km)", fontsize=14, fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylabel("Year")
    save(fig, "02_monthly_heatmap.png")


# ── 3. Pace trend over time (rolling 30-run average) ─────────────────────────

def chart_pace_trend(df):
    df2 = df[df["avg_pace_min_per_km"].notna() & (df["avg_pace_min_per_km"] < 12)].copy()
    df2 = df2.sort_values("date")
    df2["pace_roll"] = df2["avg_pace_min_per_km"].rolling(30, min_periods=10).mean()

    fig, ax = plt.subplots(figsize=(14, 5))
    ax.scatter(df2["date"], df2["avg_pace_min_per_km"], alpha=0.15, s=8, color=STRAVA_ORANGE)
    ax.plot(df2["date"], df2["pace_roll"], color="#222", linewidth=2, label="30-run rolling avg")
    ax.invert_yaxis()  # faster pace = lower number = top of chart
    ax.set_title("Average Pace Over Time (min/km)", fontsize=14, fontweight="bold")
    ax.set_ylabel("Pace (min/km)")
    ax.set_xlabel("Date")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(
        lambda v, _: f"{int(v)}:{int((v % 1) * 60):02d}"
    ))
    ax.legend()
    save(fig, "03_pace_trend.png")


# ── 4. Distance distribution histogram ───────────────────────────────────────

def chart_distance_distribution(df):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(df["distance_km"], bins=50, color=STRAVA_ORANGE, edgecolor="white", alpha=0.9)
    for marker, label in [(5, "5K"), (10, "10K"), (21.1, "Half"), (42.2, "Full")]:
        ax.axvline(marker, color="#333", linestyle="--", linewidth=1)
        ax.text(marker + 0.3, ax.get_ylim()[1] * 0.95, label, fontsize=8, va="top")
    ax.set_title("Distribution of Run Distances", fontsize=14, fontweight="bold")
    ax.set_xlabel("Distance (km)")
    ax.set_ylabel("Number of Runs")
    save(fig, "04_distance_distribution.png")


# ── 5. HR zone pie ───────────────────────────────────────────────────────────

def chart_hr_zones(df):
    df2 = df[df["hr_zone"].notna()]
    counts = df2["hr_zone"].value_counts()
    zone_order = ["Z1 Recovery", "Z2 Aerobic", "Z3 Tempo", "Z4 Threshold", "Z5 Max"]
    counts = counts.reindex([z for z in zone_order if z in counts.index])
    colors = ["#4575b4", "#91bfdb", "#fee090", "#fc8d59", "#d73027"][:len(counts)]

    fig, ax = plt.subplots(figsize=(7, 7))
    wedges, texts, autotexts = ax.pie(
        counts, labels=counts.index, autopct="%1.1f%%",
        colors=colors, startangle=140, pctdistance=0.82,
    )
    for at in autotexts:
        at.set_fontsize(9)
    ax.set_title("Runs by Heart Rate Zone\n(avg HR)", fontsize=14, fontweight="bold")
    save(fig, "05_hr_zones.png")


# ── 6. Weekly mileage area chart ─────────────────────────────────────────────

def chart_weekly_mileage(df):
    # One row per week (use the week_start already in the data)
    weekly = df.groupby("week_start")["distance_km"].sum().reset_index()
    weekly["week_start"] = pd.to_datetime(weekly["week_start"])
    weekly = weekly.sort_values("week_start")

    fig, ax = plt.subplots(figsize=(14, 5))
    ax.fill_between(weekly["week_start"], weekly["distance_km"], alpha=0.4, color=STRAVA_ORANGE)
    ax.plot(weekly["week_start"], weekly["distance_km"], color=STRAVA_ORANGE, linewidth=0.8)
    ax.set_title("Weekly Running Volume Over Time", fontsize=14, fontweight="bold")
    ax.set_xlabel("Week")
    ax.set_ylabel("Distance (km)")
    save(fig, "06_weekly_volume.png")


# ── 7. Pace vs distance scatter ───────────────────────────────────────────────

def chart_pace_vs_distance(df):
    df2 = df[
        df["avg_pace_min_per_km"].notna() &
        (df["avg_pace_min_per_km"].between(3, 12)) &
        (df["distance_km"] < 100)
    ].copy()

    fig, ax = plt.subplots(figsize=(10, 6))
    sc = ax.scatter(
        df2["distance_km"], df2["avg_pace_min_per_km"],
        c=df2["date"].astype("int64"), cmap="viridis", alpha=0.4, s=12
    )
    cbar = fig.colorbar(sc, ax=ax)
    # Label colorbar with years
    years_range = pd.to_datetime(df2["date"]).dt.year
    cbar.set_label("Year (darker = older)")

    ax.invert_yaxis()
    ax.set_title("Pace vs Distance (colored by recency)", fontsize=14, fontweight="bold")
    ax.set_xlabel("Distance (km)")
    ax.set_ylabel("Avg Pace (min/km)")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(
        lambda v, _: f"{int(v)}:{int((v % 1) * 60):02d}"
    ))
    for marker, label in [(21.1, "Half"), (42.2, "Full")]:
        if marker <= df2["distance_km"].max():
            ax.axvline(marker, color="#aaa", linestyle="--", linewidth=1)
            ax.text(marker + 0.3, ax.get_ylim()[0] * 0.99, label, fontsize=8)
    save(fig, "07_pace_vs_distance.png")


# ── 8. Day-of-week run frequency ─────────────────────────────────────────────

def chart_day_of_week(df):
    order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    counts = df["day_of_week"].value_counts().reindex(order)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(counts.index, counts.values, color=STRAVA_ORANGE, edgecolor="white")
    ax.set_title("Runs by Day of Week", fontsize=14, fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylabel("Number of Runs")
    ax.tick_params(axis="x", rotation=30)
    save(fig, "08_day_of_week.png")


# ── 9. Weather condition breakdown ───────────────────────────────────────────

def chart_weather(df):
    df2 = df[df["weather_condition"].notna()]
    counts = df2["weather_condition"].value_counts()

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(counts.index, counts.values, color=STRAVA_ORANGE, edgecolor="white")
    ax.set_title("Runs by Weather Condition", fontsize=14, fontweight="bold")
    ax.set_xlabel("Number of Runs")
    save(fig, "09_weather_conditions.png")


# ── 10. Pace vs temperature scatter ─────────────────────────────────────────

def chart_pace_vs_temp(df):
    df2 = df[
        df["avg_pace_min_per_km"].notna() &
        df["weather_temp_c"].notna() &
        df["avg_pace_min_per_km"].between(3, 12) &
        df["weather_temp_c"].between(-30, 45)
    ].copy()

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(df2["weather_temp_c"], df2["avg_pace_min_per_km"],
               alpha=0.3, s=10, color=STRAVA_ORANGE)

    # Trend line
    z = pd.Series(df2["weather_temp_c"]).values
    y = df2["avg_pace_min_per_km"].values
    m, b = pd.Series(y).corr(pd.Series(z)), 0
    # Simple numpy polyfit via pandas
    coeffs = pd.DataFrame({"x": z, "y": y}).dropna()
    import numpy as np
    p = np.polyfit(coeffs["x"], coeffs["y"], 1)
    x_line = pd.Series([coeffs["x"].min(), coeffs["x"].max()])
    ax.plot(x_line, p[0]*x_line + p[1], color="#222", linewidth=2, label="trend")

    ax.invert_yaxis()
    ax.set_title("Pace vs Temperature", fontsize=14, fontweight="bold")
    ax.set_xlabel("Temperature (°C)")
    ax.set_ylabel("Avg Pace (min/km)")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(
        lambda v, _: f"{int(v)}:{int((v % 1) * 60):02d}"
    ))
    ax.legend()
    save(fig, "10_pace_vs_temperature.png")


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    print("Loading data...")
    df = load()
    print(f"  {len(df)} runs loaded\n")

    print("Generating charts:")
    chart_annual_distance(df)
    chart_monthly_heatmap(df)
    chart_pace_trend(df)
    chart_distance_distribution(df)
    chart_hr_zones(df)
    chart_weekly_mileage(df)
    chart_pace_vs_distance(df)
    chart_day_of_week(df)
    chart_weather(df)
    chart_pace_vs_temp(df)

    print(f"\nAll charts saved to {CHARTS_DIR}")


if __name__ == "__main__":
    main()
