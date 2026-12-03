"""Parse, clean, and analyze SWPC solar wind and Kp data.

Alert rules (simple heuristics, documented in the README):

- WATCH  -- the interplanetary magnetic field (IMF) Bz component (GSM)
  stays at or below -5 nT for at least 10 consecutive minutes. Strongly
  southward Bz is the condition that lets solar wind energy couple into
  the magnetosphere, so a sustained southward interval is worth flagging
  even when nothing else is extreme.
- ALERT  -- Bz <= -5 nT *and* solar wind speed >= 500 km/s at the same
  time for at least 30 consecutive minutes (fast wind pressing on a
  southward field is the classic geomagnetic storm driver), or a
  3-hour Kp index of 5 or higher (NOAA's G1 minor storm threshold).
"""

from __future__ import annotations

import pandas as pd

BZ_WATCH_NT = -5.0          # southward Bz threshold, nT
WATCH_MIN_MINUTES = 10      # minimum sustained duration for a WATCH
ALERT_SPEED_KMS = 500.0     # fast solar wind threshold, km/s
ALERT_MIN_MINUTES = 30      # minimum sustained duration for an ALERT
KP_STORM = 5.0              # NOAA G1 geomagnetic storm threshold
ROLLING_WINDOW_MIN = 60     # rolling statistics window, minutes


def parse_solar_wind(wind_records: list, mag_records: list) -> pd.DataFrame:
    """Merge the plasma and magnetic field feeds into one time series.

    Only rows flagged ``active`` (SWPC's designated real-time source
    spacecraft) are kept, so the merged series never mixes spacecraft.
    """
    wind = pd.DataFrame(wind_records)
    mag = pd.DataFrame(mag_records)
    wind = wind[wind["active"] == True]  # noqa: E712 - JSON booleans
    mag = mag[mag["active"] == True]  # noqa: E712

    wind = wind[["time_tag", "proton_speed", "proton_density",
                 "proton_temperature"]].rename(columns={
                     "proton_speed": "speed_kms",
                     "proton_density": "density_cm3",
                     "proton_temperature": "temperature_k",
                 })
    mag = mag[["time_tag", "bz_gsm", "bt"]].rename(
        columns={"bz_gsm": "bz_nt", "bt": "bt_nt"})

    for frame in (wind, mag):
        frame["time_tag"] = pd.to_datetime(frame["time_tag"], utc=True)

    merged = pd.merge(wind, mag, on="time_tag", how="inner")
    merged = (merged.sort_values("time_tag")
              .drop_duplicates("time_tag")
              .reset_index(drop=True))
    return merged


def parse_kp(kp_records: list) -> pd.DataFrame:
    """Parse the NOAA planetary K-index feed (3-hour cadence)."""
    kp = pd.DataFrame(kp_records)
    kp["time_tag"] = pd.to_datetime(kp["time_tag"], utc=True)
    kp = kp.rename(columns={"Kp": "kp"})
    return kp.sort_values("time_tag").reset_index(drop=True)


def add_rolling_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Add centered 60-minute rolling mean/std for the main quantities."""
    out = df.copy()
    for col in ("speed_kms", "density_cm3", "bz_nt"):
        rolled = out[col].rolling(ROLLING_WINDOW_MIN, center=True,
                                  min_periods=1)
        out[f"{col}_roll_mean"] = rolled.mean()
        out[f"{col}_roll_std"] = rolled.std()
    return out


def _sustained_runs(mask: pd.Series, times: pd.Series,
                    min_minutes: int) -> list[dict]:
    """Return runs where ``mask`` is True for at least ``min_minutes``.

    The feeds are 1-minute cadence, so a run of N consecutive True rows
    spans N minutes (timestamps are checked to be 1 minute apart).
    """
    runs = []
    start = None
    prev_time = None
    for is_true, t in zip(mask, times):
        contiguous = (prev_time is not None
                      and (t - prev_time).total_seconds() == 60)
        if is_true and (start is None or not contiguous):
            start = t
        if not is_true and start is not None:
            runs.append((start, prev_time))
            start = None
        prev_time = t
    if start is not None:
        runs.append((start, prev_time))
    events = []
    for run_start, run_end in runs:
        minutes = int((run_end - run_start).total_seconds() // 60) + 1
        if minutes >= min_minutes:
            events.append({"start": run_start, "end": run_end,
                           "duration_min": minutes})
    return events


def detect_events(df: pd.DataFrame, kp: pd.DataFrame) -> pd.DataFrame:
    """Apply the WATCH / ALERT rules and return an events table."""
    events: list[dict] = []

    southward = df["bz_nt"] <= BZ_WATCH_NT
    for run in _sustained_runs(southward, df["time_tag"], WATCH_MIN_MINUTES):
        window = df[(df["time_tag"] >= run["start"])
                    & (df["time_tag"] <= run["end"])]
        events.append({
            "level": "WATCH",
            "rule": f"Bz <= {BZ_WATCH_NT} nT for >= {WATCH_MIN_MINUTES} min",
            **run,
            "detail": f"min Bz {window['bz_nt'].min():.2f} nT, "
                      f"mean speed {window['speed_kms'].mean():.0f} km/s",
        })

    storm_favorable = southward & (df["speed_kms"] >= ALERT_SPEED_KMS)
    for run in _sustained_runs(storm_favorable, df["time_tag"],
                               ALERT_MIN_MINUTES):
        window = df[(df["time_tag"] >= run["start"])
                    & (df["time_tag"] <= run["end"])]
        events.append({
            "level": "ALERT",
            "rule": f"Bz <= {BZ_WATCH_NT} nT and speed >= "
                    f"{ALERT_SPEED_KMS:.0f} km/s for >= "
                    f"{ALERT_MIN_MINUTES} min",
            **run,
            "detail": f"min Bz {window['bz_nt'].min():.2f} nT, "
                      f"max speed {window['speed_kms'].max():.0f} km/s",
        })

    for _, row in kp[kp["kp"] >= KP_STORM].iterrows():
        events.append({
            "level": "ALERT",
            "rule": f"Kp >= {KP_STORM:.0f} (NOAA G1 storm threshold)",
            "start": row["time_tag"],
            "end": row["time_tag"] + pd.Timedelta(hours=3),
            "duration_min": 180,
            "detail": f"Kp {row['kp']:.2f}",
        })

    columns = ["level", "rule", "start", "end", "duration_min", "detail"]
    if not events:
        return pd.DataFrame(columns=columns)
    return (pd.DataFrame(events)
            .sort_values("start")
            .reset_index(drop=True)[columns])


def summarize(df: pd.DataFrame, kp: pd.DataFrame,
              events: pd.DataFrame) -> dict:
    """Build the summary statistics dictionary for a run."""
    def stats(series: pd.Series) -> dict:
        return {"min": float(series.min()), "max": float(series.max()),
                "mean": float(series.mean()),
                "median": float(series.median())}

    return {
        "solar_wind": {
            "rows": int(len(df)),
            "start_utc": str(df["time_tag"].min()),
            "end_utc": str(df["time_tag"].max()),
            "speed_kms": stats(df["speed_kms"]),
            "density_cm3": stats(df["density_cm3"]),
            "bz_nt": stats(df["bz_nt"]),
            "bt_nt": stats(df["bt_nt"]),
            "minutes_bz_southward_le_-5nt":
                int((df["bz_nt"] <= BZ_WATCH_NT).sum()),
            "minutes_speed_ge_500kms":
                int((df["speed_kms"] >= ALERT_SPEED_KMS).sum()),
        },
        "kp": {
            "rows": int(len(kp)),
            "start_utc": str(kp["time_tag"].min()),
            "end_utc": str(kp["time_tag"].max()),
            "max_kp": float(kp["kp"].max()),
            "intervals_kp_ge_4": int((kp["kp"] >= 4).sum()),
            "intervals_kp_ge_5_storm": int((kp["kp"] >= KP_STORM).sum()),
        },
        "events": {
            "watch": int((events["level"] == "WATCH").sum())
            if len(events) else 0,
            "alert": int((events["level"] == "ALERT").sum())
            if len(events) else 0,
        },
    }
