"""Audit the panel and compare markets only within shared bulletins."""

import json

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from .pipeline import COLUMNS

CROPS = ["Green Chillies", "Tomato", "Carrot", "Leeks", "Beans"]
PAIR = ["Kandy", "Dambulla"]
KEY = ["date", "variety", "market"]
INK, MUTED, GREEN, GOLD, PALE = "#132f35", "#4b6266", "#00776b", "#c65b30", "#dfe9e6"


def read_panel(path):
    frame = pd.read_csv(path, usecols=list(COLUMNS))
    # Parse each convention explicitly. dayfirst=True can swap ISO months and days.
    if frame.empty:
        raise ValueError("Empty panel")
    fmt = "%d/%m/%Y" if "/" in frame.date.iloc[0] else "%Y-%m-%d"
    frame["date"] = pd.to_datetime(frame.date, format=fmt)
    if frame[KEY].isna().any().any() or frame.duplicated(KEY).any():
        raise ValueError("Expected a unique, complete date/variety/market key")
    return frame


def usable(frame):
    correct_mid = (frame.price_min.add(frame.price_max).div(2).round(2)
                   .sub(frame.price_mid).abs().lt(1e-8))
    return frame.loc[frame.price_min.gt(0) & frame.price_max.ge(frame.price_min)
                     & correct_mid].copy()


def compare(frame):
    """Positive signed gaps mean the Kandy midpoint was higher."""
    results = []
    monthly = []
    for crop in CROPS:
        quotes = frame.loc[frame.variety.eq(crop) & frame.market.isin(PAIR)]
        pairs = (quotes.pivot(index="date", columns="market", values="price_mid")
                 .reindex(columns=PAIR).dropna())
        if pairs.empty:
            continue
        gap = pairs.Kandy - pairs.Dambulla
        results.append(dict(variety=crop, paired_dates=len(gap), kandy_higher=int((gap > 0).sum()),
                            equal=int((gap == 0).sum()), dambulla_higher=int((gap < 0).sum()),
                            kandy_higher_pct=round(100 * (gap > 0).mean(), 2),
                            median_gap=gap.median()))
        groups = pairs.resample("MS")
        month = groups.median()
        month["paired_dates"] = groups.size()
        month["variety"] = crop
        monthly.append(month.reset_index())
    if not results:
        raise ValueError("No shared Kandy and Dambulla quotes for the five study crops")
    return pd.DataFrame(results), pd.concat(monthly, ignore_index=True)


def save(fig, path):
    fig.savefig(path, dpi=165, facecolor="white")
    plt.close(fig)


def plot_pairs(summary, path):
    fig, ax = plt.subplots(figsize=(11, 5.1))
    fig.subplots_adjust(left=.20, right=.88, bottom=.21, top=.72)
    fig.text(.04, .89, "How often was each market higher?", size=22, weight="bold", color=INK)
    fig.text(.04, .80, "Share of bulletins with a usable quote in both markets", size=12, color=MUTED)
    y = range(len(summary))
    start = pd.Series(0., index=summary.index)
    for col, label, color, x in [
        ("kandy_higher", "Kandy higher", GREEN, .04),
        ("equal", "Tie", PALE, .235),
        ("dambulla_higher", "Dambulla higher", GOLD, .33),
    ]:
        width = 100 * summary[col] / summary.paired_dates
        ax.barh(y, width, left=start, color=color, height=.68)
        for i, value in enumerate(width):
            if value >= 4:
                ax.text(start.iloc[i] + value / 2, i, f"{value:.1f}%", ha="center",
                        va="center", color=INK if color == PALE else "white",
                        weight="bold", size=8 if color == PALE else 11)
        start += width
        fig.text(x, .09, "■", color=color, size=15)
        fig.text(x + .023, .092, label, color=INK, size=10)
    for i, n in enumerate(summary.paired_dates):
        ax.text(102, i, f"{n:,} pairs", va="center", color=MUTED, size=10)
    ax.set(yticks=list(y), yticklabels=summary.variety, xlim=(0, 100), xticks=[])
    ax.invert_yaxis()
    ax.tick_params(length=0, pad=12, labelsize=12, colors=INK)
    ax.spines[:].set_visible(False)
    fig.text(.96, .09, "Source  /  HARTI daily bulletins", color=MUTED, ha="right", size=10)
    save(fig, path)


def plot_tomato(monthly, path):
    series = monthly[monthly.variety.eq("Tomato")].set_index("date")
    if series.empty:
        return
    fig, ax = plt.subplots(figsize=(11, 5.2))
    fig.subplots_adjust(left=.085, right=.96, bottom=.21, top=.72)
    fig.text(.04, .89, "Tomato prices across two wholesale markets", size=21, weight="bold", color=INK)
    fig.text(.04, .80, "Monthly median of paired bulletin midpoints  /  nominal Sri Lankan rupees",
             size=11.5, color=MUTED)
    for market, color, style in zip(PAIR, [GREEN, GOLD], ["-", "--"]):
        ax.plot(series.index, series[market], label=market, color=color, lw=2, ls=style,
                marker="o" if len(series) < 12 else None)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color=PALE)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=7, colors=MUTED)
    if len(series) > 24:
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    else:
        ax.set_xticks(series.index, series.index.strftime("%b %y"), rotation=30)
    ax.legend(frameon=False, ncol=2, loc="upper left", fontsize=11)
    fig.text(.96, .045, "Source  /  HARTI daily bulletins", color=MUTED, ha="right", size=10)
    save(fig, path)


def report(path, output):
    frame = read_panel(path)
    valid = usable(frame)
    summary, monthly = compare(valid)
    output.mkdir(parents=True, exist_ok=True)
    stats = dict(rows=len(frame), numeric=int(frame.price_mid.count()), usable=len(valid),
                 dates=frame.date.nunique(), markets=frame.market.nunique(),
                 raw_labels=frame.variety.nunique(), usable_labels=valid.variety.nunique(),
                 start=str(frame.date.min().date()), end=str(frame.date.max().date()))
    (output / "audit.json").write_text(json.dumps(stats, indent=2) + "\n")
    summary.to_csv(output / "comparison.csv", index=False)
    monthly.to_csv(output / "monthly.csv", index=False)
    coverage = valid.groupby("market").agg(first=("date", "min"), last=("date", "max"),
                                             dates=("date", "nunique"), quotes=("price_mid", "size"))
    coverage.to_csv(output / "coverage.csv")
    plot_pairs(summary, output / "comparison.png")
    plot_tomato(monthly, output / "tomatoes.png")
    print(summary.to_string(index=False))


def reconcile(path, original):
    rebuilt = read_panel(path).set_index(KEY).sort_index()
    saved = read_panel(original).set_index(KEY).sort_index()
    if not rebuilt.index.equals(saved.index):
        raise ValueError(f"{len(rebuilt.index.symmetric_difference(saved.index))} unmatched keys")
    fields = ["price_min", "price_max", "price_mid"]
    changed = (rebuilt[fields].ne(saved[fields]) &
               ~(rebuilt[fields].isna() & saved[fields].isna())).any(axis=1)
    raw = rebuilt.raw_value.fillna("").ne(saved.raw_value.fillna(""))
    print(f"{len(saved):,} keys matched. {changed.sum():,} numeric differences, "
          f"{raw.sum():,} raw text differences.")
