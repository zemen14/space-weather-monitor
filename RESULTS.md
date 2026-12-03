# Results

Verified run: **2026-12-03, ~23:02 UTC**, executed two ways with
identical findings:

1. `python main.py` - live download from NOAA SWPC
2. `python main.py --sample` - bundled snapshot of the same feeds

Every number below comes from those runs (`output/summary.json`,
`output/alerts.csv`). Nothing is estimated or filled in.

## Data pulled

| Feed | Rows used | Window (UTC) |
|---|---|---|
| RTSW solar wind plasma + magnetic field, merged | 1,406 one-minute records | 2026-12-02 23:02 to 2026-12-03 22:58 |
| NOAA planetary K-index | 63 three-hour intervals | 2026-11-26 00:00 to 2026-12-03 18:00 |

Only records flagged `active` in the RTSW feeds (SWPC's designated
real-time source spacecraft) were used, so plasma and field values come
from a single consistent stream.

## Solar wind statistics (24-hour window)

| Quantity | Min | Mean | Median | Max |
|---|---|---|---|---|
| Proton speed (km/s) | 367.4 | 410.8 | 413.9 | 459.5 |
| Proton density (per cm3) | 0.85 | 2.49 | 1.91 | 5.82 |
| IMF Bz, GSM (nT) | -6.32 | 0.58 | 0.51 | 6.40 |
| IMF total field Bt (nT) | 2.37 | 6.30 | 5.74 | 11.24 |

- Minutes with Bz at or below -5 nT: **11** (all in one interval, below)
- Minutes with speed at or above 500 km/s: **0**

## Events found

| Level | Start (UTC) | End (UTC) | Duration | Detail |
|---|---|---|---|---|
| WATCH | 2026-12-03 08:12 | 2026-12-03 08:22 | 11 min | Min Bz -6.32 nT, mean speed 422 km/s during the interval |

No ALERT events: the fast-wind-plus-southward-Bz rule never came close
(the wind never exceeded 460 km/s), and no Kp interval reached the
storm threshold.

## Kp index (8-day window)

- Maximum Kp: **4.67**, on 2026-11-28 at 18:00 UTC
- Intervals with Kp at or above 4: **2**
- Intervals with Kp at or above 5 (NOAA G1 storm level): **0**

## Interpretation

This was a quiet period by these measures. The solar wind stayed in a
slow, steady stream (roughly 370 to 460 km/s), the magnetic field was
mostly northward or near zero on average (mean Bz +0.58 nT), and the one
genuinely southward excursion lasted only 11 minutes, long enough to
flag as a WATCH but, at these wind speeds, not the kind of sustained
driving associated with a geomagnetic storm. The Kp record agrees: the
most disturbed day in the window, November 28, peaked at Kp 4.67,
active but below storm level, and conditions settled afterward.

The honest summary is that the pipeline's value in this run is
demonstrating detection on real data, including a true negative: most
of the window correctly produced no alerts.
