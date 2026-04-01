# Strava Running Analysis

An exploratory analysis of five years of personal running data (2021–2026) exported from Strava, built as a portfolio project to demonstrate data wrangling, visualization, and sports science concepts.

## What's Inside

The notebook covers six areas:

| Section | Topic |
|---------|-------|
| 1 | Dataset overview & HR data coverage |
| 2 | Training volume — weekly mileage trends, monthly breakdown, run frequency heatmap |
| 3 | **Heart rate & effort** — zone distribution by year, aerobic efficiency trends, relative effort |
| 4 | **Race & performance** — race identification, pace trends by run length, grade-adjusted pace |
| 5 | Habits — day of week, time of day, easy/hard training balance |
| 6 | Weather — temperature vs. pace |

All charts are interactive (Plotly) — hover, zoom, and filter directly in the notebook.

## Skills Demonstrated

- **Data wrangling** with pandas: duplicate column handling, unit conversion (km → miles, m/s → min/mile), derived metrics
- **Interactive visualization** with Plotly Express and Graph Objects
- **Sports science concepts**: HR zone training, aerobic efficiency (cardiac drift), grade-adjusted pace
- **Race detection** via regex pattern matching on activity names

## Data

The analysis uses `activities.csv` from a personal Strava export (~1,500 runs). Raw GPS files, photos, and other personal data are excluded from this repo.

**Columns used:** `Activity Date`, `Activity Type`, `Activity Name`, `Distance` (km), `Moving Time` (sec), `Average Heart Rate`, `Max Heart Rate`, `Relative Effort`, `Average Grade Adjusted Pace`, `Weather Temperature`, `Elevation Gain`

## Running Locally

```bash
# Install dependencies
pip install pandas numpy plotly jupyter

# Launch notebook
jupyter notebook "Strava Running Analysis.ipynb"
```

Update `DATA_PATH` in the first code cell if your `activities.csv` lives elsewhere.

## Project Structure

```
.
├── Strava Running Analysis.ipynb   # Main analysis notebook
├── export_3270951 copy/
│   └── activities.csv              # Strava activity data (runs, rides, etc.)
└── README.md
```

---

*Geoff Bell · Exeter, NH*
