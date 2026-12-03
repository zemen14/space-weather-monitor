"""Generate the overview figure: solar wind speed, IMF Bz, and Kp."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from .analyze import BZ_WATCH_NT, KP_STORM


def plot_overview(df: pd.DataFrame, kp: pd.DataFrame,
                  events: pd.DataFrame, out_path: Path) -> Path:
    """Write a three-panel PNG summarizing one analysis run."""
    fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=False)
    fig.suptitle("Space Weather Monitor - NOAA SWPC real-time data",
                 fontsize=13)

    watch = events[events["level"] == "WATCH"] if len(events) else events

    # Panel 1: solar wind speed with 60-minute rolling mean.
    ax = axes[0]
    ax.plot(df["time_tag"], df["speed_kms"], lw=0.7, color="tab:blue",
            label="Speed (1 min)")
    ax.plot(df["time_tag"], df["speed_kms_roll_mean"], lw=1.6,
            color="darkblue", label="60 min rolling mean")
    ax.set_ylabel("Speed (km/s)")
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(alpha=0.3)

    # Panel 2: IMF Bz (GSM) with the southward threshold and WATCH shading.
    ax = axes[1]
    ax.plot(df["time_tag"], df["bz_nt"], lw=0.7, color="tab:red",
            label="Bz GSM (1 min)")
    ax.plot(df["time_tag"], df["bz_nt_roll_mean"], lw=1.4,
            color="darkred", label="60 min rolling mean")
    ax.axhline(BZ_WATCH_NT, color="black", ls="--", lw=1,
               label=f"WATCH threshold ({BZ_WATCH_NT} nT)")
    ax.axhline(0, color="gray", lw=0.6)
    for _, event in watch.iterrows():
        ax.axvspan(event["start"], event["end"], color="orange",
                   alpha=0.35)
    ax.set_ylabel("Bz (nT)")
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(alpha=0.3)

    # Panel 3: Kp index over its full (multi-day) window.
    ax = axes[2]
    colors = ["tab:red" if value >= KP_STORM else "tab:green"
              for value in kp["kp"]]
    ax.bar(kp["time_tag"], kp["kp"], width=0.1, color=colors)
    ax.axhline(KP_STORM, color="black", ls="--", lw=1,
               label=f"G1 storm threshold (Kp {KP_STORM:.0f})")
    ax.set_ylabel("Kp index")
    ax.set_xlabel("Time (UTC)")
    ax.set_ylim(0, max(9, kp["kp"].max() + 1))
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(alpha=0.3)

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=130)
    plt.close(fig)
    return out_path
