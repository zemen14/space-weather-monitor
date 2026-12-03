# Space Weather Monitor

**Author:** Zemen Bariagabr, B.S. Computer Engineering, UC Santa Cruz

A small research-style data pipeline that pulls **real-time solar wind and
geomagnetic activity data from NOAA's Space Weather Prediction Center
(SWPC)**, cleans and merges it, computes rolling statistics, flags
geomagnetically interesting intervals with a documented rule set, and
produces a summary figure and statistics report.

The point of the project is the full chain a space weather analyst runs
every day: spacecraft measurements at the Sun-Earth L1 point (solar wind
speed, proton density, and the interplanetary magnetic field, especially
its north-south component Bz) give roughly 30 to 60 minutes of warning
before conditions reach Earth, and the planetary Kp index summarizes how
disturbed Earth's magnetosphere actually became.

## What it does

1. **Fetch** - downloads three public SWPC JSON feeds (no API key):
   - RTSW solar wind plasma, 1-minute cadence: proton speed, density,
     temperature
   - RTSW solar wind magnetic field, 1-minute cadence: IMF Bz (GSM),
     total field Bt
   - NOAA planetary K-index, 3-hour cadence
2. **Clean and merge** - the RTSW feeds carry several spacecraft (DSCOVR,
   ACE, IMAP, SOLAR1 composite). Only rows flagged `active` (SWPC's
   designated real-time source) are kept, so the merged series is one
   consistent stream. Plasma and field data are merged on timestamp.
3. **Analyze** - 60-minute rolling mean and standard deviation for speed,
   density, and Bz, plus summary statistics for the whole window.
4. **Flag events** - two heuristic rules (below) produce a WATCH/ALERT
   event table.
5. **Report** - writes a merged CSV, an events CSV, a JSON summary, and a
   three-panel figure (speed, Bz, Kp).

## Alert rules

These are deliberately simple, transparent heuristics, not a forecast
model:

| Level | Rule |
|---|---|
| WATCH | IMF Bz (GSM) at or below **-5 nT** for at least **10 consecutive minutes**. Sustained southward Bz is the condition that lets solar wind energy couple into the magnetosphere. |
| ALERT | Bz at or below -5 nT **and** solar wind speed at or above **500 km/s** simultaneously for at least **30 consecutive minutes**, **or** any 3-hour **Kp at or above 5** (NOAA's G1 minor geomagnetic storm threshold). |

## Data sources

All data is public domain U.S. government data from NOAA SWPC:

- RTSW plasma: https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json
- RTSW magnetic field: https://services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json
- Planetary K-index: https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json
- Product overview: https://www.swpc.noaa.gov/products/real-time-solar-wind

(The older `/products/solar-wind/plasma-7-day.json` style endpoints
returned HTTP 404 as of December 2026; this project uses the current
`/json/rtsw/` endpoints.)

## How to run

```bash
pip install -r requirements.txt
python main.py            # live download from SWPC, then analyze
python main.py --sample   # offline: analyze the bundled sample snapshot
```

Requirements: Python 3.10+, pandas, matplotlib. Everything else is the
standard library.

### Outputs

| File | Contents |
|---|---|
| `data/raw/` | Raw JSON responses, cached with a UTC timestamp (gitignored) |
| `data/processed/solar_wind_merged.csv` | Merged 1-minute time series with rolling statistics |
| `data/processed/kp.csv` | Parsed Kp table |
| `output/alerts.csv` | WATCH / ALERT events found in the window |
| `output/summary.json` | Run statistics |
| `figures/solar_wind_overview.png` | Three-panel figure: speed, Bz, Kp |

### Bundled sample data

`data/sample/` contains a snapshot of the actual SWPC feeds captured on
**2026-12-03** (solar wind: 2026-12-02 23:01 to 2026-12-03 22:57 UTC;
Kp: 2026-11-26 to 2026-12-03), saved after the same cleaning the live
pipeline performs. `--sample` mode and the automatic fallback (if a live
feed is unreachable) use this snapshot, and the run prints which mode it
is in. It is real measured data, not synthetic data.

## Sample findings

From the run on 2026-12-03 (full numbers in [RESULTS.md](RESULTS.md)):

- The 24-hour solar wind window was **quiet**: speed ranged 367 to
  460 km/s (mean 411 km/s) and never reached the 500 km/s fast-wind
  threshold.
- Bz dipped southward once: a single **11-minute interval on
  2026-12-03, 08:12-08:22 UTC**, bottoming at **-6.32 nT**, which the
  rules flag as one WATCH event. No ALERT was triggered.
- Over the 8-day Kp window, the highest Kp was **4.67** (2026-11-28
  18:00 UTC), below the Kp 5 storm threshold, so the period had active
  moments but no geomagnetic storm by NOAA's scale.

## Limitations

- The RTSW feeds only expose roughly the **last 24 hours** of 1-minute
  data, and the Kp feed about 8 days, so this is a monitoring snapshot,
  not a climatology tool. Longer studies need archived data (for example
  NASA OMNIWeb).
- The alert rules are fixed thresholds on single quantities. Real
  geomagnetic response also depends on how long conditions persist, the
  solar wind electric field, and preconditioning of the magnetosphere,
  none of which a two-threshold rule captures.
- Kp is a 3-hour index, so it cannot localize activity more precisely
  than that, and it lags the solar wind measurements.
- 1-minute RTSW data is real-time and minimally processed; it contains
  occasional gaps and spikes that a production pipeline would filter
  more aggressively.

## Repository layout

```
main.py                  entry point (fetch -> analyze -> plot -> report)
space_weather/
  fetch.py               SWPC feed downloads + raw caching
  analyze.py             parsing, merging, rolling stats, event rules
  plot.py                three-panel overview figure
data/sample/             bundled real-data snapshot for offline runs
output/                  generated alerts + summary (gitignored)
figures/                 generated figure
RESULTS.md               findings from the verified run
```
