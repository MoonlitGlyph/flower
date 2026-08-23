"""Reusable plots used by the analysis notebooks."""

import calendar
import math

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def rainbow_colors(n: int, cmap_name: str = "rainbow", reverse: bool = False):
    """Sample *n* evenly spaced colors from a Matplotlib colormap."""
    values = np.linspace(0, 1, n)
    return plt.get_cmap(cmap_name)(values[::-1] if reverse else values)


def rainbow(n: int):
    """Return the notebook's traditional reversed gist-rainbow palette."""
    return rainbow_colors(n, "gist_rainbow", True)


def plot_monthly_series(
    data: pd.Series, *, title: str, ylabel: str, value_format: str = ",",
    xlabel: str = "Month", month_interval: int = 3,
    figsize: tuple[int, int] = (16, 6), marker: str = "o",
    annotate: bool = True,
):
    """Plot and optionally annotate a datetime-indexed monthly series."""
    if data.empty:
        raise ValueError("Cannot plot an empty Series.")
    if not isinstance(data.index, pd.DatetimeIndex):
        raise TypeError("The Series must have a DatetimeIndex.")
    fig, ax = plt.subplots(figsize=figsize)
    ax.plot(data.index, data.values, marker=marker)
    if annotate:
        for date, value in data.items():
            if not pd.isna(value):
                ax.annotate(format(value, value_format), xy=(date, value),
                            xytext=(0, 7), textcoords="offset points",
                            ha="center", fontsize=8)
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=month_interval))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax.grid(alpha=0.3)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig, ax


def plot_hourly_bars(
    data: pd.Series, *, title: str, ylabel: str, value_format: str = ",",
    value_suffix: str = "", xlabel: str = "Hour of Day",
    figsize: tuple[int, int] = (14, 5), annotate: bool = True,
):
    """Plot a series as a complete 24-hour bar chart."""
    if data.empty:
        raise ValueError("Cannot plot an empty Series.")
    hourly_data = data.reindex(range(24), fill_value=0)
    fig, ax = plt.subplots(figsize=figsize)
    bars = ax.bar(hourly_data.index, hourly_data.values)
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    ax.set_xticks(range(24), [f"{hour:02d}:00" for hour in range(24)],
                  rotation=45, ha="right")
    if annotate:
        ax.bar_label(bars, labels=[f"{format(v, value_format)}{value_suffix}"
                                  for v in hourly_data.values], padding=3,
                     fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig, ax


def plot_artist_barh(
    data: pd.Series, *, title: str, xlabel: str, ylabel: str,
    value_format: str = ",.1f", value_suffix: str = "",
    figsize: tuple[int, int] = (12, 8), color: str = "#1DB954",
):
    """Plot a labeled horizontal artist ranking."""
    if data.empty:
        raise ValueError("Cannot plot an empty Series.")
    fig, ax = plt.subplots(figsize=figsize)
    bars = ax.barh(data.index.astype(str), data.values, color=color)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    ax.bar_label(bars, labels=[f"{v:{value_format}}{value_suffix}"
                              for v in data.values], padding=3)
    ax.grid(axis="x", linestyle="--", alpha=0.2)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig, ax


def compute_month_hour_heatmap(data: pd.DataFrame, year: int, month: int) -> pd.DataFrame:
    """Aggregate listening hours into a date-by-hour matrix for one month."""
    month_start = pd.Timestamp(year=year, month=month, day=1)
    month_end = month_start + pd.offsets.MonthEnd(0)
    month_data = (data.dropna(subset=["local_ts", "ms_played"])
                  .loc[lambda x: (x["local_ts"].dt.year == year) &
                       (x["local_ts"].dt.month == month)]
                  .assign(date=lambda x: x["local_ts"].dt.date,
                          hour=lambda x: x["local_ts"].dt.hour,
                          listening_hours=lambda x: x["ms_played"] / 3_600_000))
    dates = pd.date_range(month_start, month_end, freq="D").date
    return (month_data.groupby(["date", "hour"])["listening_hours"].sum()
            .unstack(fill_value=0).reindex(index=dates, columns=range(24), fill_value=0))


def plot_month_heatmap_grid(
    heatmaps: dict[int, pd.DataFrame], year: int, months=None, ncols: int = 4,
    figsize_per_panel=(8, 5), cmap: str = "Blues", shared_scale: bool = True,
    grid_linewidth: float = 0.4, grid_alpha: float = 0.95,
    grid_color_position: float = 0.12, spine_color_position: float = 0.95,
):
    """Plot monthly date-by-hour heatmaps in a shared grid."""
    months = list(sorted(heatmaps) if months is None else months)
    nrows = math.ceil(len(months) / ncols)
    fig, axes = plt.subplots(nrows, ncols,
        figsize=(figsize_per_panel[0] * ncols, figsize_per_panel[1] * nrows),
        constrained_layout=True, squeeze=False)
    axes = axes.flatten()
    vmax = max(heatmaps[m].to_numpy().max() for m in months) if shared_scale else None
    colormap = plt.get_cmap(cmap)
    grid_color = (*colormap(grid_color_position)[:3], grid_alpha)
    spine_color = (*colormap(spine_color_position)[:3], grid_alpha)
    image = None
    for ax, month in zip(axes, months):
        heatmap = heatmaps[month]
        n_days, n_hours = heatmap.shape
        image = ax.pcolormesh(np.arange(n_hours + 1), np.arange(n_days + 1),
            heatmap.values, cmap=colormap, shading="flat", vmin=0, vmax=vmax,
            edgecolors=grid_color, linewidth=grid_linewidth)
        for spine in ax.spines.values():
            spine.set_color(spine_color)
            spine.set_linewidth(1)
        ax.set_xlim(0, n_hours)
        ax.set_ylim(n_days, 0)
        ax.set_aspect("auto")
        ax.set(title=f"{calendar.month_name[month]} {year}", xlabel="Hour", ylabel="Date")
        hour_ticks = list(range(0, 24, 3))
        ax.set_xticks([h + 0.5 for h in hour_ticks],
                      [f"{h:02d}:00" for h in hour_ticks], rotation=45,
                      ha="right", fontsize=8)
        day_ticks = list(range(0, len(heatmap), 2))
        ax.set_yticks([d + 0.5 for d in day_ticks],
                      [pd.Timestamp(heatmap.index[i]).strftime("%d %b")
                       for i in day_ticks], fontsize=8)
        ax.tick_params(which="both", length=0)
    for ax in axes[len(months):]:
        ax.set_visible(False)
    fig.suptitle(f"Spotify Listening by Day and Hour — {year}", fontsize=16)
    if image is not None and shared_scale:
        colorbar = fig.colorbar(image, ax=list(axes[:len(months)]), shrink=0.85, pad=0.02)
        colorbar.set_label("Listening Hours")
        colorbar.outline.set_edgecolor(spine_color)
        colorbar.outline.set_linewidth(1)
    return fig, axes
