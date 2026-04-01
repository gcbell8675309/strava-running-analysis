# Tableau Dashboard Design

Step-by-step guide to building the Strava running analysis workbook in Tableau Desktop.

## Data Source Setup

1. Open Tableau Desktop
2. Connect → **Text File** → select `data/processed/runs.csv`
3. Ensure field types are correct:
   - `date` → Date
   - `datetime` → Date & Time
   - `year`, `month` → Number (Whole)
   - All `_km`, `_mi`, `_min`, `_s`, `_hr`, `_pct`, `_m` fields → Number (Decimal)
   - `week_start` → Date
   - All text fields → String

## Calculated Fields to Add

Create these calculated fields in Tableau (Analysis → Create Calculated Field):

### Pace Label (formatted)
```
// Converts decimal min/km back to MM:SS display
STR(INT([Avg Pace Min Per Km])) + ":" +
RIGHT("0" + STR(INT(([Avg Pace Min Per Km] % 1) * 60)), 2)
```

### Run Length Category
```
IF [Distance Km] < 5 THEN "< 5K"
ELSEIF [Distance Km] < 10 THEN "5–10K"
ELSEIF [Distance Km] < 16 THEN "10–16K"
ELSEIF [Distance Km] < 25 THEN "16–25K"
ELSEIF [Distance Km] < 42.5 THEN "25–42K"
ELSE "Ultra (42K+)"
END
```

### Season
```
IF [Month] IN (12, 1, 2) THEN "Winter"
ELSEIF [Month] IN (3, 4, 5) THEN "Spring"
ELSEIF [Month] IN (6, 7, 8) THEN "Summer"
ELSE "Fall"
END
```

### Pace Inverted (for axis — lower is faster)
Use `[Avg Pace Min Per Km]` on a reversed axis.
Check **"Reversed"** in the Axis dialog to put faster paces at the top.

---

## Dashboard 1: Overview

**Purpose:** Career snapshot — who I am as a runner.

### Sheet 1A — KPI Banner
- Four text/number marks showing:
  - Total Runs: `COUNT([Activity Id])`
  - Total Distance: `SUM([Distance Km])` formatted as `#,##0 " km"`
  - Total Elevation: `SUM([Elevation Gain M])` formatted as `#,##0 " m"`
  - Avg Weekly Km (last 52 weeks): filtered `SUM / 52`
- Layout: horizontal band across top of dashboard

### Sheet 1B — Annual Distance Bar
- Columns: `YEAR([Date])`
- Rows: `SUM([Distance Km])`
- Mark type: Bar
- Color: Strava orange `#FC4C02`
- Add reference line: average annual distance
- Label bars with `SUM([Distance Km])` formatted as `#,##0`

### Sheet 1C — Cumulative Distance Area
- Columns: `[Date]` (continuous)
- Rows: `SUM([Cumulative Km])` — or use a running total table calc on `Distance Km`
- Mark type: Area
- Color: light orange fill

### Sheet 1D — Monthly Run Count Calendar Heatmap
- Columns: `MONTH([Date])`
- Rows: `YEAR([Date])`
- Mark type: Square
- Color: `COUNT([Activity Id])` → orange palette
- Label: count

**Dashboard layout:**
```
[ 1A: KPI Banner                        ]
[ 1B: Annual Distance  | 1C: Cumulative ]
[ 1D: Monthly Heatmap                   ]
```

---

## Dashboard 2: Performance

**Purpose:** Pace trends, improvement over time, best efforts.

### Sheet 2A — Pace Trend (30-run rolling avg)
- Columns: `[Date]` (continuous, exact date)
- Rows: `AVG([Avg Pace Min Per Km])`
- Mark type: Circle (individual runs, low opacity) + Line (table calc rolling avg)
- Reverse Y-axis
- Add reference line for overall average pace
- Tooltip: date, pace label, distance

### Sheet 2B — Pace vs Distance Scatter
- Columns: `[Distance Km]`
- Rows: `[Avg Pace Min Per Km]` (reversed axis)
- Color: `[Year]` (sequential palette — shows improvement over time)
- Add vertical reference lines at 10, 21.1, 42.2 km
- Filter: pace between 3:00 and 12:00; distance < 60 km

### Sheet 2C — Best Efforts Table
Group by Run Length Category, show minimum pace:
- Dimensions: `[Run Length Category]`
- Measures: `MIN([Avg Pace Min Per Km])` (displayed as pace label)
- Format as a text table sorted by distance category

### Sheet 2D — Day-of-Week Frequency
- Columns: `[Day Of Week]`
- Rows: `COUNT([Activity Id])`
- Sort: Mon → Sun
- Mark type: Bar

**Dashboard layout:**
```
[ 2A: Pace Trend (full width)           ]
[ 2B: Pace vs Distance | 2C: Best Efforts | 2D: Day-of-Week ]
```

---

## Dashboard 3: Training Load

**Purpose:** Volume, intensity, and recovery patterns.

### Sheet 3A — Weekly Volume Area
- Columns: `[Week Start]` (continuous date)
- Rows: `SUM([Weekly Km])` (or `SUM([Distance Km])` with week granularity)
- Mark type: Area
- Add reference band for average ± 1 SD

### Sheet 3B — HR Zone Donut / Bar
- Dimensions: `[Hr Zone]`
- Measure: `COUNT([Activity Id])`
- Mark type: Bar (horizontal)
- Sort by zone order (Z1 → Z5)
- Color coded: blue → red

### Sheet 3C — Relative Effort Distribution
- Mark type: Histogram (bin `[Relative Effort]` in groups of 10)
- Color: `[Hr Zone]`

### Sheet 3D — Monthly Average Heart Rate
- Columns: `MONTH([Date])`, `YEAR([Date])`
- Rows: `AVG([Avg Hr])`
- Mark type: Line, one line per year
- Color: `[Year]`

**Dashboard layout:**
```
[ 3A: Weekly Volume (full width)        ]
[ 3B: HR Zones | 3C: Effort | 3D: Monthly HR ]
```

---

## Dashboard 4: Conditions

**Purpose:** How weather affects performance.

### Sheet 4A — Pace by Temperature (Scatter + Trend)
- Columns: `[Weather Temp C]`
- Rows: `[Avg Pace Min Per Km]` (reversed)
- Mark type: Circle (low opacity)
- Add a trend line (linear regression)
- Color: `[Season]`

### Sheet 4B — Average Pace by Weather Condition
- Columns: `[Weather Condition]`
- Rows: `AVG([Avg Pace Min Per Km])` (reversed)
- Mark type: Bar
- Sort descending (slowest conditions on left)
- Exclude nulls

### Sheet 4C — Distance by Season
- Columns: `[Season]`
- Rows: `SUM([Distance Km])`
- Mark type: Bar, sorted Winter/Spring/Summer/Fall

### Sheet 4D — Temperature Range Histogram
- Bin `[Weather Temp C]` in groups of 5°C
- Rows: `COUNT([Activity Id])`
- Shows what temperatures you most commonly run in

**Dashboard layout:**
```
[ 4A: Pace vs Temp (scatter, large)     ]
[ 4B: Pace by Condition | 4C: Distance by Season | 4D: Temp Histogram ]
```

---

## Formatting Guidelines

- **Font:** Tableau Book or system sans-serif
- **Primary color:** `#FC4C02` (Strava orange) for featured marks
- **Background:** White (`#FFFFFF`) with light grid lines (`#F5F5F5`)
- **Titles:** Bold, 14pt
- **Tooltip:** Include activity name, date, distance, pace, and HR where available
- **Filters to add as dashboard controls:**
  - Year range slider
  - Run Length Category multi-select
  - HR Zone multi-select

---

## MCP Configuration (for future Tableau Cloud upgrade)

When you publish this workbook to Tableau Cloud, add a `.mcp.json` to the
project root (already gitignored) to enable Claude Code to query it live:

```json
{
  "mcpServers": {
    "tableau": {
      "command": "npx",
      "args": ["-y", "@tableau/mcp-server"],
      "env": {
        "TABLEAU_SERVER_URL": "https://YOUR-SITE.online.tableau.com",
        "TABLEAU_SITE_ID": "YOUR-SITE-ID",
        "TABLEAU_PAT_NAME": "YOUR-TOKEN-NAME",
        "TABLEAU_PAT_VALUE": "YOUR-TOKEN-VALUE"
      }
    }
  }
}
```

Install the MCP server:
```bash
npm install -g @tableau/mcp-server
```

Then restart Claude Code — Tableau tools will appear and you can ask:
> "What was my total distance in 2024?"
> "Compare my pace in summer vs winter."
> "List all runs longer than 30km."
