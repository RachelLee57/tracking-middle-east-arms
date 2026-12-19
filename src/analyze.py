"""Aggregate the displayed annual bilateral TIV values."""
import pandas as pd

KEY = ["recipient", "period_start", "period_end", "partial_period"]


def summarize(frame, config):
    first, last, width = (config[k] for k in ("start_year", "end_year", "period_years"))
    if type(width) is not int or width < 1:
        raise ValueError("period_years must be a positive integer")
    data = frame.copy()
    start = first + (data.year.astype(int) - first) // width * width
    data["period_start"] = start
    data["period_end"] = (start + width - 1).clip(upper=last)
    data["partial_period"] = start + width - 1 > last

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
    shares, summary = summarize(frame, config)
    output = root / config["processed"]
    shares.to_csv(output / "supplier_shares.csv", index=False)
    summary.to_csv(output / "recipient_periods.csv", index=False)
    print("Recipient periods", summary.status.value_counts().to_dict())
    return shares, summary
