#!/usr/bin/env python3
"""Space Weather Monitor - end-to-end run.

Usage:
    python main.py            # fetch live NOAA SWPC data, then analyze
    python main.py --sample   # analyze the bundled sample snapshot instead

Live mode downloads the three SWPC feeds (see space_weather/fetch.py),
caches the raw JSON under data/raw/, and falls back to the bundled
sample with a clear message if a feed cannot be reached.

Outputs:
    data/processed/solar_wind_merged.csv   merged 1-minute time series
    data/processed/kp.csv                  parsed Kp table
    output/alerts.csv                      WATCH / ALERT events found
    output/summary.json                    run statistics
    figures/solar_wind_overview.png        three-panel overview plot
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from space_weather import analyze, fetch  # noqa: E402
from space_weather.plot import plot_overview  # noqa: E402

SAMPLE_DIR = ROOT / "data" / "sample"


def load_sample() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the bundled snapshot (real SWPC data captured 2026-12-03)."""
    wind = pd.read_csv(SAMPLE_DIR / "solar_wind_sample.csv",
                       parse_dates=["time_tag"])
    kp = pd.read_csv(SAMPLE_DIR / "kp_sample.csv",
                     parse_dates=["time_tag"])
    return wind, kp


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true",
                        help="use the bundled sample snapshot, no network")
    args = parser.parse_args()

    kp: pd.DataFrame
    if args.sample:
        print("Mode: bundled sample snapshot (data/sample/)")
        df, kp = load_sample()
    else:
        print("Mode: live download from NOAA SWPC ...")
        try:
            records = fetch.fetch_all(ROOT / "data" / "raw")
        except Exception as exc:  # network or feed format problem
            print(f"Live fetch failed ({exc!r}); "
                  "falling back to the bundled sample snapshot.")
            df, kp = load_sample()
        else:
            df = analyze.parse_solar_wind(records["wind"], records["mag"])
            kp = analyze.parse_kp(records["kp"])

    df = analyze.add_rolling_stats(df)
    events = analyze.detect_events(df, kp)
    summary = analyze.summarize(df, kp, events)
    summary["mode"] = "sample" if args.sample else "live"

    processed = ROOT / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    df.to_csv(processed / "solar_wind_merged.csv", index=False)
    kp.to_csv(processed / "kp.csv", index=False)

    output = ROOT / "output"
    output.mkdir(parents=True, exist_ok=True)
    events.to_csv(output / "alerts.csv", index=False)
    (output / "summary.json").write_text(json.dumps(summary, indent=2))

    figure = plot_overview(df, kp, events,
                           ROOT / "figures" / "solar_wind_overview.png")

    sw = summary["solar_wind"]
    print(f"Solar wind: {sw['rows']} merged 1-min rows, "
          f"{sw['start_utc']} to {sw['end_utc']}")
    print(f"  speed  min {sw['speed_kms']['min']:.0f} / "
          f"mean {sw['speed_kms']['mean']:.0f} / "
          f"max {sw['speed_kms']['max']:.0f} km/s")
    print(f"  Bz     min {sw['bz_nt']['min']:.2f} / "
          f"mean {sw['bz_nt']['mean']:.2f} / "
          f"max {sw['bz_nt']['max']:.2f} nT")
    print(f"Kp: {summary['kp']['rows']} intervals, "
          f"max Kp {summary['kp']['max_kp']:.2f}, "
          f"{summary['kp']['intervals_kp_ge_5_storm']} at storm level")
    print(f"Events: {summary['events']['watch']} WATCH, "
          f"{summary['events']['alert']} ALERT")
    for _, event in events.iterrows():
        print(f"  [{event['level']}] {event['start']} -> {event['end']} "
              f"({event['duration_min']} min) {event['detail']}")
    print(f"Wrote {figure.relative_to(ROOT)}, output/summary.json, "
          "output/alerts.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
