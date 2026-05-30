"""Aggregate a *_daily CSV to *_monthly.

Required input columns: date, value, plus any spatial id columns.
Output groups by (spatial keys, year, month) and sums value.
"""
from __future__ import annotations

import argparse

import pandas as pd


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()

    df = pd.read_csv(args.input)
    if "date" not in df.columns:
        raise SystemExit("input is missing required column: date")

    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month

    group_cols = [c for c in df.columns if c.endswith("_id")] + ["year", "month"]
    out = df.groupby(group_cols, as_index=False)["value"].sum()
    out.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()
