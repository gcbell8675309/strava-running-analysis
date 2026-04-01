"""
process_strava.py
Cleans and reshapes Strava export activities.csv into runs.csv for Tableau.
"""

import csv
import math
from datetime import datetime, timedelta
from pathlib import Path

RAW_CSV = Path(__file__).parent.parent / "export_3270951" / "activities.csv"
OUT_CSV = Path(__file__).parent.parent / "data" / "processed" / "runs.csv"


# ── helpers ──────────────────────────────────────────────────────────────────

def parse_float(val, default=None):
    try:
        return float(val) if val.strip() else default
    except (ValueError, AttributeError):
        return default


def parse_int(val, default=None):
    try:
        return int(float(val)) if val.strip() else default
    except (ValueError, AttributeError):
        return default


def parse_date(val):
    """Return datetime from Strava date string like 'Oct 30, 2013, 3:28:09 PM'."""
    for fmt in ("%b %d, %Y, %I:%M:%S %p", "%b %d, %Y, %H:%M:%S"):
        try:
            return datetime.strptime(val.strip(), fmt)
        except ValueError:
            continue
    return None


def mps_to_min_per_km(mps):
    """Convert m/s to min/km pace string (e.g. '5:32')."""
    if not mps or mps <= 0:
        return None
    seconds_per_km = 1000 / mps
    mins = int(seconds_per_km // 60)
    secs = int(seconds_per_km % 60)
    return f"{mins}:{secs:02d}"


def mps_to_min_per_km_decimal(mps):
    """Convert m/s to decimal minutes per km (for Tableau calculations)."""
    if not mps or mps <= 0:
        return None
    return round(1000 / mps / 60, 4)


def week_start(dt):
    """Return the Monday of the week containing dt."""
    return (dt - timedelta(days=dt.weekday())).strftime("%Y-%m-%d")


WEATHER_CONDITIONS = {
    "1": "Clear",
    "2": "Partly Cloudy",
    "3": "Mostly Cloudy",
    "4": "Overcast",
    "5": "Rain",
    "6": "Snow",
    "7": "Thunderstorm",
    "8": "Fog",
}


def map_weather(val):
    if not val or not val.strip():
        return None
    # Strava exports condition as a float string like "1.0"
    key = str(int(float(val.strip())))
    return WEATHER_CONDITIONS.get(key, val.strip())


def hr_zone(hr):
    """Simple 5-zone HR classification (approximate; update thresholds if known)."""
    if hr is None:
        return None
    if hr < 115:
        return "Z1 Recovery"
    if hr < 140:
        return "Z2 Aerobic"
    if hr < 160:
        return "Z3 Tempo"
    if hr < 175:
        return "Z4 Threshold"
    return "Z5 Max"


# ── main ─────────────────────────────────────────────────────────────────────

def process():
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    with open(RAW_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        all_rows = list(reader)

    runs = [r for r in all_rows if r.get("Activity Type", "").strip() == "Run"]
    print(f"Total activities: {len(all_rows)}, Runs: {len(runs)}")

    # Sort oldest → newest for streak calculation
    parsed = []
    for r in runs:
        dt = parse_date(r.get("Activity Date", ""))
        if dt:
            parsed.append((dt, r))
    parsed.sort(key=lambda x: x[0])

    # ── compute weekly mileage for each run ──────────────────────────────────
    weekly_km: dict[str, float] = {}
    for dt, r in parsed:
        wk = week_start(dt)
        dist_m = parse_float(r.get("Distance", "")) or 0
        weekly_km[wk] = weekly_km.get(wk, 0) + dist_m / 1000

    # ── compute cumulative distance ──────────────────────────────────────────
    cumulative_km = 0.0

    output_rows = []
    for dt, r in parsed:
        dist_m = parse_float(r.get("Distance", "")) or 0
        dist_km = dist_m / 1000
        cumulative_km += dist_km

        avg_speed = parse_float(r.get("Average Speed", ""))  # m/s
        max_speed = parse_float(r.get("Max Speed", ""))      # m/s
        moving_s  = parse_float(r.get("Moving Time", ""))    # seconds
        elapsed_s = parse_float(r.get("Elapsed Time", ""))   # seconds
        avg_hr    = parse_float(r.get("Average Heart Rate", ""))
        max_hr    = parse_float(r.get("Max Heart Rate", ""))
        elevation = parse_float(r.get("Elevation Gain", ""))
        calories  = parse_float(r.get("Calories", ""))
        cadence   = parse_float(r.get("Average Cadence", ""))
        rel_effort = parse_float(r.get("Relative Effort", ""))
        weather_temp = parse_float(r.get("Weather Temperature", ""))
        humidity  = parse_float(r.get("Humidity", ""))
        steps     = parse_int(r.get("Total Steps", ""))
        training_load = parse_float(r.get("Training Load", ""))
        grade_adj_dist_m = parse_float(r.get("Grade Adjusted Distance", ""))

        wk = week_start(dt)

        row = {
            # Identity
            "activity_id":        r.get("Activity ID", "").strip(),
            "activity_name":      r.get("Activity Name", "").strip(),
            "date":               dt.strftime("%Y-%m-%d"),
            "datetime":           dt.strftime("%Y-%m-%d %H:%M:%S"),
            "year":               dt.year,
            "month":              dt.month,
            "month_name":         dt.strftime("%B"),
            "day_of_week":        dt.strftime("%A"),
            "week_start":         wk,
            "quarter":            f"Q{math.ceil(dt.month / 3)}",

            # Distance
            "distance_km":        round(dist_km, 3) if dist_km else None,
            "distance_mi":        round(dist_km * 0.621371, 3) if dist_km else None,
            "grade_adj_dist_km":  round(grade_adj_dist_m / 1000, 3) if grade_adj_dist_m else None,

            # Time
            "moving_time_s":      moving_s,
            "moving_time_min":    round(moving_s / 60, 2) if moving_s else None,
            "elapsed_time_s":     elapsed_s,

            # Pace
            "avg_pace_min_per_km":       mps_to_min_per_km_decimal(avg_speed),
            "avg_pace_label":            mps_to_min_per_km(avg_speed),
            "max_pace_min_per_km":       mps_to_min_per_km_decimal(max_speed),
            "avg_speed_mps":             avg_speed,

            # Heart rate
            "avg_hr":             avg_hr,
            "max_hr":             max_hr,
            "hr_zone":            hr_zone(avg_hr),

            # Elevation
            "elevation_gain_m":   elevation,

            # Effort / training
            "calories":           calories,
            "relative_effort":    rel_effort,
            "training_load":      training_load,
            "average_cadence":    cadence,
            "total_steps":        steps,

            # Weather
            "weather_temp_c":     weather_temp,
            "weather_temp_f":     round(weather_temp * 9/5 + 32, 1) if weather_temp is not None else None,
            "humidity_pct":       round(humidity * 100, 1) if humidity is not None else None,
            "weather_condition":  map_weather(r.get("Weather Condition", "")),

            # Aggregates
            "weekly_km":          round(weekly_km.get(wk, 0), 3),
            "weekly_mi":          round(weekly_km.get(wk, 0) * 0.621371, 3),
            "cumulative_km":      round(cumulative_km, 3),
            "cumulative_mi":      round(cumulative_km * 0.621371, 3),

            # Notes
            "description":        r.get("Activity Description", "").strip() or None,
        }
        output_rows.append(row)

    # ── write output ─────────────────────────────────────────────────────────
    fieldnames = list(output_rows[0].keys())
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"Written {len(output_rows)} runs to {OUT_CSV}")

    # ── summary stats ─────────────────────────────────────────────────────────
    total_km = sum(r["distance_km"] or 0 for r in output_rows)
    years = sorted({r["year"] for r in output_rows})
    print(f"\nSummary:")
    print(f"  Date range:    {output_rows[0]['date']} → {output_rows[-1]['date']}")
    print(f"  Total runs:    {len(output_rows)}")
    print(f"  Total distance:{total_km:,.1f} km  ({total_km * 0.621371:,.1f} mi)")
    print(f"  Years covered: {years[0]}–{years[-1]}")


if __name__ == "__main__":
    process()
