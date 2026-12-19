"""Aggregate the displayed annual bilateral TIV values."""
import pandas as pd

KEY = ["recipient", "period_start", "period_end", "partial_period"]


def summarize(frame, config, mode="fixed"):
    first, last, width = (config[k] for k in ("start_year", "end_year", "period_years"))
    if type(width) is not int or width < 1:
        raise ValueError("period_years must be a positive integer")
    if mode not in {"annual", "fixed", "rolling"}:
        raise ValueError("Unknown timeline mode")
    if mode == "annual":
        width = 1
    data = frame.copy()
    start = first + (data.year.astype(int) - first) // width * width
    data["period_start"] = start
    data["period_end"] = (start + width - 1).clip(upper=last)
    data["partial_period"] = start + width - 1 > last

    if mode == "rolling":
        # An observation contributes once to each complete window containing it.
        data = pd.concat([frame.assign(period_start=frame.year.astype(int) - offset)
                          for offset in range(width)], ignore_index=True)
        data["period_end"] = data.period_start + width - 1
        data = data[(data.period_start >= first) & (data.period_end <= last)].copy()
        data["partial_period"] = False

    # min_count leaves a completely unobserved group blank.
    shares = (data.groupby(KEY + ["supplier"])["tiv_millions"]
              .sum(min_count=1).reset_index())
    groups = shares.groupby(KEY)["tiv_millions"]
    total = groups.transform("sum", min_count=1)
    shares["share_pct"] = 100.0 * shares.tiv_millions / total.where(total > 0)
    shares["is_leader"] = ((shares.tiv_millions == groups.transform("max"))
                           & (total > 0)).fillna(False)

    summary = groups.sum(min_count=1).rename("total_tiv_millions").to_frame()
    # HHI uses fractional shares. Missing and zero-only groups stay undefined.
    squared = shares.assign(square=(shares.share_pct / 100) ** 2)
    summary["supplier_hhi"] = squared.groupby(KEY).square.sum(min_count=1)
    leaders = shares[shares.is_leader].groupby(KEY)
    summary["leading_suppliers"] = leaders.supplier.agg(" | ".join)
    summary["leading_share_pct"] = leaders.share_pct.first()
    summary["status"] = "leader"
    summary.loc[leaders.size().reindex(summary.index, fill_value=0) > 1, "status"] = "tie"
    summary.loc[summary.total_tiv_millions == 0, "status"] = "zero"
    summary.loc[summary.total_tiv_millions.isna(), "status"] = "missing"
    return shares, summary.reset_index()


def analyze(frame, root, config):
    output = root / config["processed"]
    timelines = {}
    for mode in ("fixed", "annual", "rolling"):
        shares, summary = summarize(frame, config, mode)
        suffix = "" if mode == "fixed" else f"_{mode}"
        shares.to_csv(output / f"supplier_shares{suffix}.csv", index=False)
        summary.to_csv(output / f"recipient_periods{suffix}.csv", index=False)
        print(mode, len(summary), "recipient periods")
        timelines[mode] = (shares, summary)
    return timelines
